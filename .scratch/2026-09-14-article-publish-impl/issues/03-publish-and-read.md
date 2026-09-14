# 03: 作者可发布、读者可读线上稿

**What to build:** 作者能把制作稿发布成线上稿（同 id 同步）；读者可不登录列表或按 id 读已发布内容。按 id 读走可降级缓存，且不会把制作稿正文泄漏给读者。

**Blocked by:** 02: 作者可保存并查看自己的制作稿

**Status:** resolved

- [x] `POST /api/v1/articles/{id}/publish` 需访问令牌；两边状态均为已发布；成功返回更新后的制作稿。
- [x] 发布在同一关系型事务里写入制作库并 upsert 线上库，成败一起（Dao 提交）。
- [x] `GET /api/v1/published-articles` 与 `GET /api/v1/published-articles/{id}` 可不带令牌；只返回已发布线上稿；形状与制作稿相同（含正文，带作者用户名，不带邮箱）。
- [x] 未发布的 id 对读者返回 404。
- [x] `PATCH` 制作稿之后，读者仍读到发布时的旧正文；制作稿状态为未发布。
- [x] 按 id 读线上稿做 cache-aside：key 带线上稿命名空间，与制作稿/账号隔离；列表不缓存；制作稿不缓存；提交成功后才记快照；`PATCH` 制作稿不改线上稿缓存。
- [x] 非作者发布别人的稿返回 404。

## Answer

作者用访问令牌 `POST /api/v1/articles/{id}/publish`：`MakingArticleDao` 在同一事务里把制作稿打成已发布并按同 id upsert 线上库（表 `online_articles`），失败回滚。成功后 Repository 才把线上稿快照写入 `fasterapi:online-article:v1`。读者可不带令牌 `GET /api/v1/published-articles` 与 `GET /{id}`，只看到已发布线上稿（含正文、作者用户名、不带邮箱）；未发布 id 与非作者发布均为 404。`PATCH` 只改制作库并打成未发布，不碰线上行也不改线上稿缓存。
