# 创作者与读者的 HTTP 契约

Type: grilling
Labels: wayfinder:grilling
Status: resolved

Blocked by: 01

## Question

文章对 HTTP 长什么样？webook 用 `POST /articles/edit|publish|withdraw` 和 `GET /articles/pub/:id`；本仓库用户账号是 REST（`POST/GET/PATCH/DELETE /api/v1/users`）。

需要定下：

- 创作者：保存（只写制作库）、发布（同步到线上库）、隐藏、按作者列出制作稿、按 id 打开制作稿，各用什么方法与路径。
- 读者：按 id 读已发布线上稿；要不要已发布列表。
- 线上稿响应要不要带作者的账号信息（例如用户名），还是只带 `author_id`。
- 与现有 `/api/v1` 前缀是否对齐。

身份如何进入请求由 [作者身份如何进入 API](01-author-identity.md) 回答，本票只消费那个约定，不再重开登录讨论。

## Answer

跟本仓库账号 API：前缀 `/api/v1`，制作稿与线上稿分成两个集合，发布/隐藏是动作不是改字段。

创作者（必须带访问令牌；列表只含当前账号的制作稿）：

- `POST /api/v1/articles` 新建制作稿（只写制作库）
- `PATCH /api/v1/articles/{id}` 改制作稿标题/正文（只写制作库）
- `GET /api/v1/articles` 列出当前账号的制作稿
- `GET /api/v1/articles/{id}` 打开自己的制作稿
- `POST /api/v1/articles/{id}/publish` 发布
- `POST /api/v1/articles/{id}/hide` 隐藏

读者（可不带令牌）：

- `GET /api/v1/published-articles` 已发布线上稿列表
- `GET /api/v1/published-articles/{id}` 读一篇已发布线上稿

分页与账号列表相同：`offset` / `limit`。列表项与详情同一形状（含正文，不做摘要），与 `users` 一致。制作稿与线上稿响应都带 `author_id` 和用户名，不带邮箱。发布、隐藏成功返回更新后的制作稿，与 `GET /articles/{id}` 同一形状。

本票不设 `DELETE`。硬删除归 [文章状态机与硬删除](03-article-status-machine.md)。登录路径归 [登录、刷新与退出的契约](06-login-refresh-logout.md)。评论路径归 [扁评论的操作面与隐藏后可见性](05-comment-surface.md)。
