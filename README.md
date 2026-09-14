# FastAPI MySQL User Demo

异步 FastAPI Demo：作者在制作库里写文章，发布后读者从线上库阅读，并可对已发布线上稿发表评论。账号用用户名和密码登录，访问令牌识别当前账号。业务载体用来展示调用链

`API → Service → Repository → Dao / Cache`

以及存储 client 的目录布局。

## 分层

- **API**：HTTP 契约、校验、异常到状态码。当前账号从 `Authorization: Bearer` 里的访问令牌解析。
- **Service**：业务规则。账号路径仍由 UserService 做用户名/邮箱唯一性预检查并 `commit` / `rollback`，只依赖 Repository 与 Session。文章与评论的同库关系型事务由 Dao 提交，ArticleService 不持有 Session。
- **Repository**：数据抽象。组合对应 Dao 与 Cache。按 ID 读账号或已发布线上稿做 cache-aside；写路径走 Dao；提交成功后才记住或忘记快照。
- **Dao**：存储适配。一个 Dao 可以挂多个存储 client。当前 UserDao 同时接收 SQLAlchemy Session 和 Redis client；账号表读写走 Session。ORM 实体留在 Dao 内部，对外返回 DO。文章的新建/保存/发布/隐藏和评论的创建/删除，由 Dao 开启并提交同一 MySQL 事务。
- **Cache**：可丢弃加速层，不是 Dao。失败则视为未命中或写入无操作（fail-open）。

账号 **DO**、文章 **DO**、评论 **DO** 都是 Schema 的一种。HTTP 响应直接复用这些 DO，不平行维护第二套字段。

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

MySQL 是唯一真相源。Redis 只保存可丢弃的账号详情快照和已发布线上稿按 id 快照。`GET /ready` 只检查 MySQL。

## 目录

- `app/api`：路由
- `app/ioc.py`：组合根（dishka Provider，组装 Service / Repository / Dao / Cache / Session）
- `app/services`：业务规则；账号路径的提交仍在 Service，文章与评论的提交在 Dao
- `app/repositories`：数据抽象；其下 `dao/` 为存储适配，`cache/` 为缓存协作对象
- `app/db/sqlalchemy`：关系型 client（Engine、Session、元数据）
- `app/db/redis`：非关系型 client（Redis 协议与构造）
- `app/models`：SQLAlchemy ORM（仅 Dao 使用）
- `app/schemas`：请求 Schema 与账号 / 文章 / 评论 DO

## 前置

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/)
- 已有 MySQL，库和账号事先建好（应用不会自动建库）
- 可选：Redis。没有 Redis 时查询会回源 MySQL，写入仍成功

## 配置

```bash
cp .env.example .env
```

按环境修改 MySQL、Redis，以及访问令牌签名密钥与寿命、刷新令牌寿命。示例文件不含真实凭据。本地 `.env` 不要提交。

`CREATE_TABLES_ON_STARTUP` 默认开启：启动时用 SQLAlchemy `create_all()` **只创建尚不存在的表**（`users`、`refresh_tokens`、`making_articles`、`online_articles`、`comments`），不会升级已有表，也不能替代 Alembic。

已有 `users` 表如果还没有密码列，`create_all()` **不会给它补 `password_hash` 列**。Demo 可以删库重建，或手工给 `users` 增加 `password_hash`（`VARCHAR(255) NOT NULL`）并写上哈希后再启动。新库则一次建全。

## 运行

```bash
uv sync
uv run uvicorn app.main:app --reload
```

- 存活：`GET /health`（不访问数据库）
- 就绪：`GET /ready`（轻量 `SELECT 1`；MySQL 不可用返回 503）
- OpenAPI：`/docs`

## 走通一遍

默认监听 `http://127.0.0.1:8000`。把下面的 `ACCESS_TOKEN` / `REFRESH_TOKEN` / 文章 id 换成实际返回值。

创建带密码的账号（响应不含密码或哈希）：

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/users \
  -H 'Content-Type: application/json' \
  -d '{"username":"alice","email":"alice@example.com","password":"s3cret-pass"}'
```

用用户名和密码登录，换访问令牌与刷新令牌：

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"alice","password":"s3cret-pass"}'
```

把访问令牌放进 `Authorization: Bearer`，写制作稿、发布、隐藏；读者不带令牌读已发布线上稿；评论创建需令牌、列出可匿名：

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/articles \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer ACCESS_TOKEN' \
  -d '{"title":"Hello","content":"World"}'

curl -sS -X POST http://127.0.0.1:8000/api/v1/articles/1/publish \
  -H 'Authorization: Bearer ACCESS_TOKEN'

curl -sS http://127.0.0.1:8000/api/v1/published-articles/1

curl -sS -X POST http://127.0.0.1:8000/api/v1/published-articles/1/comments \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer ACCESS_TOKEN' \
  -d '{"content":"Nice piece"}'

curl -sS 'http://127.0.0.1:8000/api/v1/published-articles/1/comments'

curl -sS -X POST http://127.0.0.1:8000/api/v1/articles/1/hide \
  -H 'Authorization: Bearer ACCESS_TOKEN'
```

刷新会作废旧刷新令牌，同时发放新的访问令牌和新的刷新令牌。退出只需刷新令牌：

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/auth/refresh \
  -H 'Content-Type: application/json' \
  -d '{"refresh_token":"REFRESH_TOKEN"}'

curl -sS -X POST http://127.0.0.1:8000/api/v1/auth/logout \
  -H 'Content-Type: application/json' \
  -d '{"refresh_token":"REFRESH_TOKEN"}'
```

## 账号 API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/v1/users` | 创建，必填密码（8–72），`201`；响应不含密码或哈希 |
| GET | `/api/v1/users` | 分页，`offset` 默认 0，`limit` 默认 20、最大 100 |
| GET | `/api/v1/users/{user_id}` | 单条；可走 Redis cache-aside |
| PATCH | `/api/v1/users/{user_id}` | 部分更新非密码字段；这期不改密码 |
| DELETE | `/api/v1/users/{user_id}` | 硬删除，`204` |

用户名 3–50，去空格并小写；邮箱校验后去空格并小写。冲突 `409`，不存在 `404`，校验失败 `422`。

单条查询：先读 Redis；命中返回快照；未命中或 Redis 失败则读 MySQL，存在则尽力写入 `fasterapi:user:v1:{id}`（JSON，默认 TTL 60 秒）。不存在不负缓存。分页不缓存。

创建/修改：先提交 MySQL，再尽力写最新快照。删除：先提交，再尽力删 Key。事务失败不改缓存。Redis 失败不回滚已成功的 MySQL 事务。

## 登录与令牌

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/v1/auth/login` | 用户名 + 密码；成功返回 `access_token`、`refresh_token`、`token_type: "bearer"` |
| POST | `/api/v1/auth/refresh` | 请求体 `{ "refresh_token": "..." }`；轮换刷新令牌并同时发新的访问令牌 |
| POST | `/api/v1/auth/logout` | 只需刷新令牌，不必再带访问令牌；成功 `204`；对已作废令牌再退出也 `204` |

制作稿接口、发评论、删评论：把访问令牌放进 `Authorization: Bearer`。缺令牌或令牌无效/过期返回 `401`。读已发布线上稿和列出评论不强制带令牌。

访问令牌寿命 1 天（配置 `ACCESS_TOKEN_TTL_SECONDS`）。刷新令牌寿命 7 天，不透明，入库存哈希；一个账号可多条，退出只作废当前这条。退出后已发出的访问令牌仍能用到过期。

用户名不存在、密码错误、刷新令牌无效/过期/已作废均返回同一形状的 `401`。停用账号登录返回 `403`。校验失败 `422`。

## 制作稿与线上稿

制作稿只有作者能操作，路径在 `/api/v1/articles`，均需访问令牌。线上稿给读者读，路径在 `/api/v1/published-articles`，可不带令牌。保存只写制作库；发布把制作稿按同 id 同步到线上库；隐藏改状态、留行，之后还能再发布。不提供文章删除接口。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/v1/articles` | 新建制作稿，状态为未发布，线上库此时没有对应行，`201` |
| GET | `/api/v1/articles` | 只列出当前账号自己的制作稿 |
| GET | `/api/v1/articles/{id}` | 打开自己的制作稿；别人的稿 `404` |
| PATCH | `/api/v1/articles/{id}` | 只改标题/正文，并把制作稿打成未发布；线上稿不动 |
| POST | `/api/v1/articles/{id}/publish` | 两边都变为已发布；成功返回更新后的制作稿 |
| POST | `/api/v1/articles/{id}/hide` | 已有线上稿时两张表都变为已隐藏；从未发布过则只改制作稿、不插线上行 |
| GET | `/api/v1/published-articles` | 分页列出已发布线上稿，可匿名 |
| GET | `/api/v1/published-articles/{id}` | 按 id 读已发布线上稿，可匿名；未发布或已隐藏 `404` |

标题、正文去空白后非空，标题最长 128、正文最长 65535，否则 `422`。分页与账号列表相同。响应含 id、title、content、status（`unpublished` / `published` / `hidden`）、author_id、作者用户名、created_at、updated_at，不带邮箱。列表与详情同一形状，含正文。非作者发布或隐藏别人的稿返回 `404`。

按 id 读已发布线上稿做 cache-aside：key 为 `fasterapi:online-article:v1:{id}`（与账号 `fasterapi:user:v1:{id}`、制作稿隔离），JSON，默认 TTL 60 秒。Redis 失败当未命中或写入无操作。发布提交成功后才记住快照；隐藏提交成功后忘掉该 key，避免命中已隐藏正文。任何列表不缓存；制作稿不缓存。修改制作稿不改线上稿缓存，读者继续命中上一版已发布快照。

## 评论

评论挂在已发布线上稿上，不走 Redis。没有修改评论正文的接口，也不能回复。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/v1/published-articles/{id}/comments` | 需访问令牌；`201` |
| GET | `/api/v1/published-articles/{id}/comments` | 可匿名列出；分页与账号列表相同 |
| DELETE | `/api/v1/published-articles/{id}/comments/{comment_id}` | 仅评论者本人成功，`204`；删别人的或乱 id `404`；文章作者无额外删除权 |

线上稿不存在或不是已发布时，创建与列出均 `404`。正文去空白后 1–1024 字符，否则 `422`。隐藏后再发布，原先的评论仍可列出。响应含评论者用户名，不含邮箱。

## 测试

普通测试覆盖依赖，不读 `.env`，不连接真实 MySQL 或 Redis。

```bash
uv run pytest
uv run ruff check
uv run ruff format --check
uv run mypy app tests
```

真实 MySQL / Redis 验证必须由调用者显式提供专用配置后执行，与上面的自动化结果分开看。
