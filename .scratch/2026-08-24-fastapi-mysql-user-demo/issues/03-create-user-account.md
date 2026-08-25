# 03: 创建用户账号

**What to build:** 让 API 调用方能够创建用户账号，并完整展示请求如何经过 UserService、UserRepository 和请求级 AsyncSession 写入 MySQL。创建流程应提供稳定的字段校验、唯一性冲突和事务失败语义。

**Blocked by:** 02: 连接 MySQL 并提供数据库就绪检查.

**Status:** completed

- [x] `POST /api/v1/users` 接收用户名、邮箱和可选启用状态，创建成功返回 `201 Created` 和完整用户账号响应。
- [x] 用户名去除首尾空格、转为小写且长度为 3 到 50；邮箱经过标准格式校验、去除首尾空格、转为小写且不超过 255；启用状态默认为 true。
- [x] 空白用户名、非法邮箱和其他请求字段错误返回 `422 Unprocessable Entity`。
- [x] 数据库会话依次注入 UserRepository 和 UserService，路由只依赖 UserService，不直接操作 Session 或 Repository。
- [x] UserRepository 负责查询、添加、刷新等持久化操作，但不提交、不回滚，也不抛出 HTTPException。
- [x] UserService 在写入成功时提交事务，在持久化失败时回滚事务。
- [x] Service 预检查用户名和邮箱冲突，数据库唯一约束仍作为并发写入的最终保护；两类冲突均映射为 `409 Conflict`。
- [x] API 测试通过覆盖 UserService 验证 `201`、`409` 和 `422`，不连接真实 MySQL。
- [x] Service 测试使用假的 Repository 和 Session 验证成功提交、预检查冲突和持久化失败回滚。
