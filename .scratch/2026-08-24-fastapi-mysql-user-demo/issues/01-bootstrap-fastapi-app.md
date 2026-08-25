# 01: 启动可测试的 FastAPI 应用

**What to build:** 为开发者提供一个可安装、可启动、可测试的 FastAPI 应用骨架。应用应采用清晰的真实项目分层，并提供不依赖 MySQL 的存活检查，使后续数据库和用户账号功能可以在稳定基础上逐步加入。

**Blocked by:** None (can start immediately).

**Status:** completed

- [x] 项目声明 Python 3.12 兼容范围，并可使用 `uv` 安装生产依赖和开发依赖。
- [x] 应用具有明确的创建入口，可由 ASGI 服务器启动，也可由测试直接构造。
- [x] `GET /health` 不访问数据库，并在应用正常时返回 `200 OK` 和明确的存活状态。
- [x] 配置、应用入口和 API 路由职责分离，后续功能无需把所有实现堆叠到单个模块。
- [x] OpenAPI/Swagger 页面可访问，并能看到存活检查接口。
- [x] 基础测试从 HTTP/ASGI 边界验证存活检查，测试过程不读取真实 MySQL 凭据、不连接外部服务。
