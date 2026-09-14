# 登录、刷新与退出的契约

Type: grilling
Labels: wayfinder:grilling
Status: resolved

Blocked by:

## Question

身份约定已由 [作者身份如何进入 API](01-author-identity.md) 锁定：用户名密码登录换访问令牌（短 JWT）与刷新令牌（不透明、库里存哈希、可多条）；退出作废当前刷新令牌；访问令牌放 `Authorization: Bearer`。

还没锁的是这套动作的契约：

- 登录、刷新、退出、以及创建账号时如何设密码，各用什么方法与路径？是否挂在现有 `/api/v1/users` 上，还是单独的 auth 前缀？
- 请求/响应里短令牌、长令牌怎么命名和返回；刷新失败、密码错误、账号停用各是什么状态码？
- 访问令牌与刷新令牌的寿命大概多长？刷新时要不要轮换刷新令牌（旧的立刻作废、发一条新的）？
- 现有创建账号接口要不要改为同时收密码？已有无密码账号怎么处理（规格里可以假定 Demo 无历史数据）？

不要重开「要不要 JWT」「长令牌是不是 JWT」；那些已经答过。文章路径仍归 [创作者与读者的 HTTP 契约](02-http-contract.md)。

## Answer

认证走 `/api/v1/auth`，创建账号仍走 `/api/v1/users`：

- `POST /api/v1/auth/login`：用户名 + 密码，返回 `access_token`、`refresh_token`、`token_type: "bearer"`
- `POST /api/v1/auth/refresh`：body 带当前刷新令牌；作废旧刷新令牌，发放新访问令牌和新刷新令牌
- `POST /api/v1/auth/logout`：body 带刷新令牌，不必再带访问令牌；成功 204；已作废再退出也 204
- `POST /api/v1/users` 增加必填 `password`（8–72，不强制复杂度）；响应永不回传密码或哈希。这期 `PATCH` 不改密码。规格假定没有无密码历史账号。

访问令牌寿命 **1 天**，刷新令牌 **7 天**。密码哈希不可逆、不明文入库。用户名不存在、密码错误、刷新令牌无效/已作废/过期 → 401（不区分原因）。`is_active=false` → 403。校验失败 → 422。
