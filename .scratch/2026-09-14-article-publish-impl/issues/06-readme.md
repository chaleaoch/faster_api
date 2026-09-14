# 06: README 写清文章、登录与建表

**What to build:** 学习者按文档能跑通登录、写制作稿、发布、阅读、隐藏、评论；并清楚 create_all 不会给已有账号表加密码列。

**Blocked by:** 05: 读者可评论已发布线上稿

**Status:** resolved

- [x] README 说明如何创建带密码的账号、登录、把访问令牌放进 Authorization Bearer、刷新与退出。
- [x] README 说明制作稿与线上稿两套 URL、发布/隐藏动作、匿名读已发布稿、评论怎么调。
- [x] README 写明线上稿按 id 可读缓存、失败降级、隐藏后缓存会忘掉；列表与制作稿不缓存。
- [x] README 写明 create_all 只创建尚不存在的表，不能给已有 users 表补密码列；Demo 可重建库或手工补列。
- [x] 现有存活/就绪、账号 CRUD 的说明仍然成立。

## Answer

README 补上走通 curl 与契约表：创建带密码账号、登录、`Authorization: Bearer`、刷新轮换、退出；制作稿 `/api/v1/articles` 与线上稿 `/api/v1/published-articles` 两套 URL，含发布/隐藏、匿名阅读、评论。写明线上稿按 id 走 `fasterapi:online-article:v1` cache-aside、失败降级、隐藏后忘掉该 key，列表与制作稿不缓存。写明 `create_all` 只建尚不存在的表，不能给已有 `users` 补 `password_hash`，Demo 可重建库或手工补列。存活/就绪与账号 CRUD 说明保留。
