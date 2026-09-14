# 02: 作者可保存并查看自己的制作稿

**What to build:** 已登录的当前账号可以把文章写进制作库：新建、列出、按 id 打开、修改标题和正文。这些稿对读者不可见；别人的制作稿打不开。

**Blocked by:** 01: 账号可登录、刷新与退出

**Status:** resolved

- [x] 带着有效访问令牌：`POST /api/v1/articles` 新建制作稿，状态为未发布；`GET` 列表只含当前账号自己的稿；`GET /{id}` 打开自己的稿；`PATCH` 只改标题/正文并把制作稿打成未发布。
- [x] 缺令牌或令牌无效返回 401；打开或修改别人的制作稿返回 404。
- [x] 标题、正文去空白后非空，标题最长 128、正文最长 65535，否则 422。
- [x] 响应含 id、title、content、status、author_id、作者用户名、created_at、updated_at，不带邮箱；分页与账号列表相同。
- [x] 此时线上库没有对应行；不提供文章删除接口。
- [x] 文章写入由 Dao 提交（ADR-0002），Service 不再 commit；HTTP 测试覆盖上述契约。

## Answer

当前账号用访问令牌操作 `/api/v1/articles`：`POST` 新建未发布制作稿，`GET` 只列出/打开自己的稿，`PATCH` 只改标题/正文并打成未发布。缺或坏令牌 401；别人的稿 404；标题/正文去空白后非空且标题≤128、正文≤65535，否则 422。响应带 `author_username`、不带邮箱；分页与账号列表相同。无 DELETE。写入由 `MakingArticleDao` 提交，`ArticleService` 不持有 Session。本 slice 尚未建线上库表，新建只写制作库。
