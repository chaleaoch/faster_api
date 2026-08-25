# 05: 部分修改用户账号

**What to build:** 让 API 调用方只提交需要改变的字段来修改用户账号，并确保用户名、邮箱和启用状态的更新遵守与创建流程相同的数据规则、唯一性保护和事务语义。

**Blocked by:** 03: 创建用户账号.

**Status:** completed

- [x] `PATCH /api/v1/users/{user_id}` 只修改请求中明确提供的字段，并返回修改后的完整用户账号响应。
- [x] 更新用户名或邮箱时重新执行去空格、小写转换、长度或格式校验。
- [x] 更新后的用户名和邮箱继续保持唯一；业务预检查冲突和并发唯一约束冲突均返回 `409 Conflict`。
- [x] 启用状态可以在 true 和 false 之间修改，未提供的字段保持原值。
- [x] 修改不存在的用户账号返回 `404 Not Found`。
- [x] 请求字段不合法返回 `422 Unprocessable Entity`。
- [x] UserService 负责成功提交和失败回滚，UserRepository 不提交事务或抛出 HTTPException。
- [x] HTTP/ASGI 测试覆盖部分更新、停用或启用、规范化、`404`、`409` 和 `422`；Service 测试覆盖提交及回滚。
