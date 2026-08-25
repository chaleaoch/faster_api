# 04: 查询和分页浏览用户账号

**What to build:** 让 API 调用方可以查询指定用户账号并分页浏览全部账号，同时获得一致的资源不存在和分页边界反馈。

**Blocked by:** 03: 创建用户账号.

**Status:** completed

- [x] `GET /api/v1/users/{user_id}` 返回指定用户账号的完整公开字段。
- [x] 查询不存在的用户账号返回 `404 Not Found`，不会返回空成功响应。
- [x] `GET /api/v1/users` 支持 `offset` 和 `limit`，默认值分别为 0 和 20，`limit` 最大为 100。
- [x] 列表响应包含 `items`、`total`、`offset` 和 `limit`，其中 `total` 表示分页前的账号总数。
- [x] 非法分页参数由请求校验拒绝，不会触发无边界数据库查询。
- [x] 查询操作不提交事务，Repository 不泄漏 SQLAlchemy 或 HTTP 细节到响应模型。
- [x] HTTP/ASGI 测试通过覆盖 UserService 验证单条成功、单条不存在、分页默认值、分页自定义值和分页上限，不连接真实 MySQL。
