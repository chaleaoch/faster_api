# 01: 账号可登录、刷新与退出

**What to build:** 调用方创建账号时必须设密码，并能用用户名和密码换取访问令牌与刷新令牌；刷新会轮换刷新令牌；退出作废当前这条刷新令牌。现有账号增删改查在带上密码规则后仍然可用。

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] `POST /api/v1/users` 必填密码（8–72），成功响应不含密码或哈希；现有账号列表、按 id 读、改非密码字段、删除仍可用。
- [x] `POST /api/v1/auth/login` 成功返回 `access_token`、`refresh_token`、`token_type: "bearer"`。
- [x] 访问令牌寿命 1 天，刷新令牌寿命 7 天；刷新令牌不透明、入库存哈希，一个账号可多条。
- [x] `POST /api/v1/auth/refresh` 作废旧刷新令牌并同时发放新的访问令牌和新的刷新令牌。
- [x] `POST /api/v1/auth/logout` 只需刷新令牌，成功 204；对已作废令牌再退出也 204。
- [x] 用户名不存在、密码错误、刷新令牌无效/过期/已作废均返回同一形状的 401；停用账号登录返回 403；校验失败 422。
- [x] 账号路径事务仍在 Service 提交；普通 HTTP 测试覆盖登录契约且不连真实 MySQL。

## Answer

创建账号必填密码（8–72 字符，且 UTF-8 不超过 72 字节），只存 bcrypt 哈希，HTTP 响应不含密码或哈希。认证走 `POST /api/v1/auth/login|refresh|logout`：访问令牌为 1 天 JWT，刷新令牌不透明、入库存 SHA-256 哈希、寿命 7 天、可多条；刷新轮换；退出作废当前条且对已作废令牌仍 204。错凭据与坏刷新令牌同一形状 401，停用账号登录 403。账号 CRUD 事务仍在 UserService 提交；刷新令牌写入由 RefreshTokenDao 提交。HTTP 测试覆盖契约且不连真实 MySQL。
