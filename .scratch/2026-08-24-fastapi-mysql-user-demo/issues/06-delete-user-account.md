# 06: 删除用户账号

**What to build:** 让 API 调用方能够永久删除指定用户账号，并获得标准、可预测的成功和资源不存在结果。

**Blocked by:** 03: 创建用户账号.

**Status:** completed

- [x] `DELETE /api/v1/users/{user_id}` 对存在的用户账号执行硬删除，成功返回 `204 No Content` 且响应体为空。
- [x] 删除不存在的用户账号返回 `404 Not Found`。
- [x] UserService 负责删除事务的提交，并在持久化失败时回滚。
- [x] UserRepository 只执行查找和删除持久化操作，不提交事务或抛出 HTTPException。
- [x] 删除功能不引入软删除字段、恢复能力或审计历史。
- [x] HTTP/ASGI 测试通过覆盖 UserService 验证 `204` 和 `404`，Service 测试验证成功提交与失败回滚，普通测试不连接真实 MySQL。
