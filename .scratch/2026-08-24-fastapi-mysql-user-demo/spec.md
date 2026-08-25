# FastAPI + MySQL 异步用户账号 CRUD Demo

Status: completed

## Problem Statement

开发者希望得到一个可运行、可学习的 FastAPI Demo，用来理解数据库会话如何通过 FastAPI 依赖注入逐层传递给 Repository 和 Service，并最终由路由调用。功能实施前，仓库尚无业务代码和 Python 项目配置，因此缺少一条完整、真实且足够精简的参考链路。Demo 必须使用 MySQL 和异步数据库访问，同时需要避免把数据库连接、事务提交和 HTTP 错误处理混在同一层中。

## Solution

构建一个采用真实项目分层的异步用户账号 CRUD 服务。服务使用 FastAPI、SQLAlchemy 2.x Async ORM 和 `aiomysql`，通过 `.env` 连接已有 MySQL。每个请求创建独立的异步数据库会话，依次注入 UserRepository 和 UserService；Service 负责事务，Repository 负责持久化操作，API 层负责 HTTP 契约与异常映射。

服务提供用户账号的创建、分页查询、单条查询、部分修改和删除接口，并提供应用存活及数据库就绪检查。启动期间自动创建缺失的数据库表。测试以 HTTP/ASGI 边界为主要 seam，通过覆盖 Service 依赖避免连接真实 MySQL，并在 Service seam 验证提交和回滚行为。

## User Stories

1. 作为 API 调用方，我希望创建用户账号，从而可以在系统中登记一个可被唯一识别和管理的账号主体。
2. 作为 API 调用方，我希望创建成功后收到 `201 Created` 和完整账号信息，从而能够确认服务端实际保存的结果。
3. 作为 API 调用方，我希望用户名在保存前去除首尾空格并转为小写，从而避免仅因大小写或空格产生重复账号。
4. 作为 API 调用方，我希望邮箱在保存前经过格式校验、去除首尾空格并转为小写，从而保持账号数据一致。
5. 作为 API 调用方，我希望非法用户名、非法邮箱和空白字段返回 `422 Unprocessable Entity`，从而能够及时修正请求。
6. 作为 API 调用方，我希望用户名和邮箱分别保持唯一，从而不会出现身份含义冲突的用户账号。
7. 作为 API 调用方，我希望创建重复用户名或邮箱时收到 `409 Conflict`，从而能够区分数据冲突与服务器故障。
8. 作为 API 调用方，我希望按 ID 查询用户账号，从而获得指定账号的当前信息。
9. 作为 API 调用方，我希望查询不存在的账号时收到 `404 Not Found`，从而明确知道该资源不存在。
10. 作为 API 调用方，我希望分页查看用户账号列表，从而能够控制单次返回的数据量。
11. 作为 API 调用方，我希望列表响应包含 `items`、`total`、`offset` 和 `limit`，从而能够构建稳定的分页交互。
12. 作为 API 调用方，我希望 `offset` 默认为 `0`、`limit` 默认为 `20`，从而可以在不传分页参数时获得合理结果。
13. 作为系统维护者，我希望 `limit` 最大为 `100`，从而避免单次请求读取过多账号。
14. 作为 API 调用方，我希望只提交需要改变的字段来修改账号，从而不必重复发送未变化的数据。
15. 作为 API 调用方，我希望能够启用或停用用户账号，从而维护账号的可用状态。
16. 作为 API 调用方，我希望修改不存在的账号时收到 `404 Not Found`，从而避免误以为更新成功。
17. 作为 API 调用方，我希望修改后的用户名和邮箱仍执行规范化与唯一性检查，从而维持与创建接口一致的规则。
18. 作为 API 调用方，我希望删除账号成功时收到 `204 No Content`，从而获得标准的 REST 删除语义。
19. 作为 API 调用方，我希望删除不存在的账号时收到 `404 Not Found`，从而明确删除目标无效。
20. 作为开发者，我希望看到数据库会话依次注入 Repository 和 Service，从而理解 FastAPI 子依赖的实际调用链。
21. 作为开发者，我希望每个请求获得独立的 AsyncSession，从而避免在并发任务之间共享有状态会话。
22. 作为开发者，我希望请求结束后会话总能被关闭，从而使数据库连接正确归还连接池。
23. 作为开发者，我希望 Repository 只负责查询和持久化操作，从而使它不依赖 FastAPI 或 HTTP 状态码。
24. 作为开发者，我希望 Service 统一负责提交和回滚，从而可以把一个业务操作内的多个持久化步骤放在同一事务中。
25. 作为开发者，我希望事务失败后先回滚再返回业务错误，从而避免失败事务污染后续数据库操作。
26. 作为开发者，我希望数据库唯一约束作为最终并发保护，从而避免两个并发请求同时通过预检查后写入重复账号。
27. 作为运维人员，我希望通过 `.env` 配置 MySQL 主机、端口、账号、密码和数据库名，从而无需修改代码即可切换环境。
28. 作为运维人员，我希望示例配置不包含真实密码，从而避免凭据被提交到仓库。
29. 作为运维人员，我希望数据库不可用或启动建表失败时应用直接启动失败，从而避免服务在结构未知的数据库上接收业务流量。
30. 作为运维人员，我希望通过存活接口确认应用进程正在工作，从而区分应用故障和数据库故障。
31. 作为运维人员，我希望通过就绪接口执行轻量 MySQL 检查，从而判断服务当前是否可以处理数据库请求。
32. 作为 API 使用者，我希望通过 OpenAPI/Swagger 页面查看并调用接口，从而快速理解请求和响应模型。
33. 作为代码维护者，我希望配置、数据库、模型、Schema、Repository、Service 和 API 各自处于清晰模块，从而可以独立理解和修改职责。
34. 作为代码维护者，我希望应用关闭时释放异步数据库连接池，从而避免残留连接或资源泄漏。
35. 作为测试人员，我希望普通单元测试不依赖真实 MySQL，从而能快速、稳定地重复执行。
36. 作为测试人员，我希望通过 FastAPI 依赖覆盖替换 UserService，从而从最高可用 seam 验证 HTTP 外部行为。
37. 作为测试人员，我希望使用假的 Repository 和 Session 验证 Service 的提交与回滚，从而覆盖事务成功和失败分支。
38. 作为测试人员，我希望真实 MySQL 验证是显式可选操作，从而不会让普通测试意外连接或修改外部数据库。
39. 作为学习者，我希望 README 说明启动、配置、建表、调用和测试方法，从而能够独立运行并理解 Demo。
40. 作为学习者，我希望 README 明确 `create_all()` 只创建缺失表、不升级已有表，从而不会把它误认为正式迁移工具。

## Implementation Decisions

- 运行环境采用 Python 3.12，使用 `uv` 和 `pyproject.toml` 管理生产及开发依赖。
- Web 框架采用 FastAPI；数据库访问采用 SQLAlchemy 2.x Async ORM；MySQL 异步驱动采用 `aiomysql`；配置采用 Pydantic Settings。
- 数据库连接使用 `mysql+aiomysql` 方言。连接信息来自 `.env`，并提供不含真实凭据的示例配置。
- 项目采用真实分层结构，至少划分应用入口、API 路由、依赖工厂、配置、数据库会话、ORM 模型、请求/响应 Schema、Repository、Service 和业务异常模块。
- 数据库依赖为每个请求创建一个独立 AsyncSession，并使用异步上下文管理确保请求结束后关闭会话。
- 依赖链固定为数据库会话生成器到 UserRepository，再到 UserService，最后由路由接收 UserService。
- AsyncSession 不得在多个并发任务或多个请求之间共享。
- UserRepository 接收 AsyncSession，负责账号查询、分页计数、添加、刷新、修改和删除；它不提交事务，不执行回滚，也不抛出 HTTPException。
- UserService 接收 UserRepository，并统一负责写操作的 `commit()` 和异常分支的 `rollback()`。
- 创建和修改账号时，Service 先检查用户名及邮箱是否存在，以提供明确冲突反馈；数据库仍设置唯一约束，作为并发条件下的最终一致性保护。
- 持久化阶段出现唯一约束冲突时，Service 必须回滚并转换为统一的账号冲突业务异常；其他数据库异常回滚后继续向上抛出，不能伪装成成功响应。
- API 层把账号不存在异常映射为 `404 Not Found`，把账号冲突异常映射为 `409 Conflict`，把请求模型校验失败保持为 FastAPI 的 `422 Unprocessable Entity`。
- 用户账号包含：整数主键 `id`、用户名 `username`、邮箱 `email`、启用状态 `is_active` 和创建时间 `created_at`。
- `username` 去除首尾空格并转为小写，长度为 3 到 50；`email` 使用标准邮箱类型校验，去除首尾空格并转为小写，最大长度为 255；`is_active` 默认为 true；`created_at` 由数据库生成。
- 用户名和邮箱分别建立唯一约束；数据库表使用适合完整 Unicode 的 MySQL 字符集。
- 创建接口为 `POST /api/v1/users`，成功返回 `201 Created` 和用户账号响应。
- 列表接口为 `GET /api/v1/users`，支持 `offset` 和 `limit`；默认值分别为 0 和 20，`limit` 最大为 100。响应包含 `items`、`total`、`offset` 和 `limit`。
- 单条查询接口为 `GET /api/v1/users/{user_id}`，不存在时返回 `404 Not Found`。
- 部分更新接口为 `PATCH /api/v1/users/{user_id}`，只修改请求中明确提供的字段，并重新执行规范化、校验与唯一性检查。
- 删除接口为 `DELETE /api/v1/users/{user_id}`，采用硬删除；成功返回 `204 No Content`。
- `GET /health` 只验证应用进程可以响应，不访问数据库。
- `GET /ready` 使用数据库连接执行轻量 `SELECT 1`；成功表示就绪，数据库不可用时返回 `503 Service Unavailable`。
- 应用使用 FastAPI lifespan 管理启动和关闭逻辑。启动时依据 `CREATE_TABLES_ON_STARTUP` 配置，通过异步连接执行 SQLAlchemy metadata `create_all()`；默认开启，失败则应用启动失败。关闭时释放异步 Engine 的连接池。
- 普通运行默认开启启动建表；单元测试关闭启动建表，避免测试触发真实 MySQL 连接。
- 本功能不引入 Alembic。文档必须明确 `create_all()` 只创建尚不存在的表，无法把已有表升级到新的模型结构。
- 项目提供运行、环境配置、接口调用和测试说明，并明确真实 MySQL 是运行及可选集成验证的前置条件。

## Testing Decisions

- 好测试只验证可观察的外部行为，例如 HTTP 状态码、响应结构、规范化结果、业务异常、提交和回滚结果；不锁定内部函数调用顺序、私有方法或文件组织细节。
- 主要测试 seam 是 HTTP/ASGI 边界。测试通过 FastAPI 的依赖覆盖替换 UserService，在不连接 MySQL 的情况下验证所有用户账号 API 契约。
- HTTP 测试覆盖：创建成功、字段规范化、请求校验失败、账号冲突、分页默认值和上限、单条查询成功与不存在、部分更新、删除成功与不存在、存活检查和数据库未就绪响应。
- 次要测试 seam 是 UserService。只在需要验证事务语义时使用假的 UserRepository 和 Session，覆盖成功提交、预检查冲突不提交、持久化失败回滚以及异常继续传播。
- Repository 的 SQL 细节不通过脆弱的 SQL 字符串断言测试。真实查询、唯一约束和 MySQL 方言行为属于可选集成验证范围。
- 单元测试配置关闭启动建表，并覆盖 Service 或数据库依赖，保证普通测试不会读取开发环境凭据或连接外部 MySQL。
- 可选 MySQL 集成验证只能在调用者显式提供测试数据库配置后运行，并应使用专用数据库；不得默认连接开发或生产数据库。
- 功能实施前，仓库没有既有业务代码或测试，因此不存在可复用的测试先例；本功能建立的 HTTP seam 和 Service seam 是后续同类功能的参考。
- 静态验证至少包括 Python 语法/导入检查和项目格式检查；依赖可安装时执行单元测试。真实 MySQL 的启动、建表和 CRUD 结果必须与静态及单元测试结果分开报告。

## Out of Scope

- 用户登录、密码保存、密码哈希、JWT、Session Cookie、OAuth2 和权限控制。
- 把用户账号解释为客户、员工或其他业务人员，以及相关业务资料管理。
- 软删除、删除恢复、审计日志和账号变更历史。
- Docker、Docker Compose、Kubernetes 和其他部署编排。
- Alembic migration、数据库版本管理和已有表结构自动升级。
- 前端页面、管理后台和客户端 SDK。
- 缓存、消息队列、事件驱动、读写分离和分库分表。
- 在普通单元测试中连接真实 MySQL。
- 自动创建 MySQL 数据库、账号或授权；目标数据库及访问权限需事先存在。

## Further Notes

- 本规格编写时，仓库没有 FastAPI/Python 业务代码、依赖清单或测试；实现已从项目骨架完成。
- 项目现已声明 Python 3.12、FastAPI、SQLAlchemy、`aiomysql`、Uvicorn 和测试依赖，并由 `uv` 管理。
- 本机只发现 MySQL 客户端，没有确认可用的本地 MySQL 服务端；真实数据库验证依赖调用者提供的 `.env` 配置。
- `create_all()` 是为 Demo 便利性作出的明确选择。模型字段或约束发生变化时，需要手工处理数据库结构或后续引入正式迁移工具。
- FastAPI 使用 yield 依赖管理请求级资源；SQLAlchemy AsyncSession 应保持每请求/每异步任务一个实例；异步建表通过 AsyncConnection 的 `run_sync()` 调用 metadata `create_all()`。
- 参考资料：[FastAPI yield 依赖](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/)、[FastAPI lifespan](https://fastapi.tiangolo.com/advanced/events/)、[SQLAlchemy asyncio](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)、[SQLAlchemy aiomysql 方言](https://docs.sqlalchemy.org/en/21/dialects/mysql.html#aiomysql)。
