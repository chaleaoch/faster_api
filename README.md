# FastAPI MySQL User Demo

异步 FastAPI Demo：用户账号 CRUD，外加按 ID 的可降级 Redis 缓存。用来展示调用链

`API → Service → Repository → Dao / Cache`

以及存储 client 的目录布局。用户账号只是载体，重点是分层。

## 分层

- **API**：HTTP 契约、校验、异常到状态码。
- **Service**：业务规则（用户名/邮箱唯一性预检查）和事务（`commit` / `rollback`）。只依赖 Repository 与 Session。
- **Repository**：数据抽象。组合 UserDao 与 UserCache。按 ID 读取做 cache-aside；写路径走 Dao；提交成功后由 Service 请 Repository 记住或忘记快照。
- **Dao**：存储适配。一个 Dao 可以挂多个存储 client。当前 UserDao 同时接收 SQLAlchemy Session 和 Redis client；账号表读写走 Session。ORM 实体留在 Dao 内部，对外返回账号 DO。
- **Cache**：可丢弃加速层，不是 Dao。失败则视为未命中或写入无操作（fail-open）。

账号 **DO** 是 Schema 的一种。HTTP 的 `UserResponse` 直接复用 `UserDO`，不平行维护第二套字段。

对象组装在 `app/ioc.py`，由 [dishka](https://dishka.readthedocs.io/) 按 APP / REQUEST 作用域提供。路由用 `FromDishka[...]` 取值，不经过 FastAPI `Depends` 链。非 HTTP 入口可以复用同一个 `make_container()`：

```python
from app.ioc import make_container
from app.services.user import UserService


async def run() -> None:
    container = make_container()
    try:
        async with container() as request_container:
            service = await request_container.get(UserService)
            await service.list_users(offset=0, limit=20)
    finally:
        await container.close()
```

MySQL 是账号唯一真相源。Redis 只保存可丢弃的账号详情快照。`GET /ready` 只检查 MySQL。

## 目录

- `app/api`：路由
- `app/ioc.py`：组合根（dishka Provider，组装 Service / Repository / Dao / Cache / Session）
- `app/services`：事务与业务规则
- `app/repositories`：数据抽象；其下 `dao/` 为存储适配，`cache/` 为缓存协作对象
- `app/db/sqlalchemy`：关系型 client（Engine、Session、元数据）
- `app/db/redis`：非关系型 client（Redis 协议与构造）
- `app/models`：SQLAlchemy ORM（仅 Dao 使用）
- `app/schemas`：请求 Schema 与账号 DO

## 前置

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/)
- 已有 MySQL，库和账号事先建好（应用不会自动建库）
- 可选：Redis。没有 Redis 时查询会回源 MySQL，写入仍成功

## 配置

```bash
cp .env.example .env
```

按环境修改 MySQL 与 Redis。示例文件不含真实凭据。本地 `.env` 不要提交。

`CREATE_TABLES_ON_STARTUP` 默认开启：启动时用 SQLAlchemy `create_all()` **只创建尚不存在的表**，不会升级已有表，也不能替代 Alembic。

## 运行

```bash
uv sync
uv run uvicorn app.main:app --reload
```

- 存活：`GET /health`（不访问数据库）
- 就绪：`GET /ready`（轻量 `SELECT 1`；MySQL 不可用返回 503）
- OpenAPI：`/docs`

## 账号 API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/v1/users` | 创建，`201` |
| GET | `/api/v1/users` | 分页，`offset` 默认 0，`limit` 默认 20、最大 100 |
| GET | `/api/v1/users/{user_id}` | 单条；可走 Redis cache-aside |
| PATCH | `/api/v1/users/{user_id}` | 部分更新 |
| DELETE | `/api/v1/users/{user_id}` | 硬删除，`204` |

用户名 3–50，去空格并小写；邮箱校验后去空格并小写。冲突 `409`，不存在 `404`，校验失败 `422`。

单条查询：先读 Redis；命中返回快照；未命中或 Redis 失败则读 MySQL，存在则尽力写入 `fasterapi:user:v1:{id}`（JSON，默认 TTL 60 秒）。不存在不负缓存。分页不缓存。

创建/修改：先提交 MySQL，再尽力写最新快照。删除：先提交，再尽力删 Key。事务失败不改缓存。Redis 失败不回滚已成功的 MySQL 事务。

## 测试

普通测试覆盖依赖，不读 `.env`，不连接真实 MySQL 或 Redis。

```bash
uv run pytest
uv run ruff check
uv run ruff format --check
uv run mypy app tests
```

真实 MySQL / Redis 验证必须由调用者显式提供专用配置后执行，与上面的自动化结果分开看。
