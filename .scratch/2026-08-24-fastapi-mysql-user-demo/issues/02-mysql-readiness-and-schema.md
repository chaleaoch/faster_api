# 02: 连接 MySQL 并提供数据库就绪检查

**What to build:** 让运维人员可以通过环境配置把应用连接到已有 MySQL，并让应用在接收请求前创建缺失的用户账号表。应用还应分别报告进程存活和数据库就绪状态，在关闭时完整释放数据库资源。

**Blocked by:** 01: 启动可测试的 FastAPI 应用.

**Status:** completed

- [x] MySQL 主机、端口、账号、密码、数据库名和启动建表开关均可由 `.env` 配置，代码和示例配置不包含真实凭据。
- [x] 数据库使用 SQLAlchemy 2.x 异步 Engine、AsyncSession 和 `aiomysql` 方言，每个请求能够获得独立且最终关闭的 Session。
- [x] 用户账号表包含整数主键、唯一用户名、唯一邮箱、启用状态和数据库生成的创建时间，并使用支持完整 Unicode 的 MySQL 字符集。
- [x] 启动建表默认开启；开启时通过应用 lifespan 创建缺失表，MySQL 连接或建表失败会阻止应用启动。
- [x] 单元测试能够关闭启动建表，关闭后构造应用不会连接 MySQL。
- [x] `GET /ready` 通过轻量数据库查询判断就绪：数据库可用时返回成功，不可用时返回 `503 Service Unavailable`。
- [x] `GET /health` 继续保持不访问数据库，数据库故障不会改变其存活语义。
- [x] 应用关闭时释放异步 Engine 的连接池。
- [x] 就绪检查和 lifespan 行为具有不依赖真实 MySQL 的自动化测试。
