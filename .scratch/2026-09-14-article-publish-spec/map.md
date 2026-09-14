# 文章双表与扁评论规格

Labels: wayfinder:map

## Destination

为 fasterapi 产出一份可交给实现的规格：webook 风格的文章双表（制作库 / 线上库，同 ID 发布同步）加上挂在已发布线上稿上的扁评论。现有账号作为作者，用用户名密码登录；访问令牌识别当前账号，刷新令牌可退出。作者只操作自己的制作稿，读者只读已发布线上稿，同一账号可兼两种角色；隐藏改状态、不删行、可以再发布。本地图不写业务代码。

## Notes

- 领域：文章发布。每次开会先读根目录 `CONTEXT.md`。
- 技能：grilling、domain-modeling。
- 分层默认仍遵守 `docs/adr/0001-repository-dao-cache.md`。文章的同库关系型事务遵守 `docs/adr/0002-article-relational-txn-in-dao.md`，不要把账号的 Service 提交套到文章上。
- 参考 `/home/chaleaoch/github/geektime-basic-go` 里 webook 的**表结构**和 Save / Publish / Withdraw / Sync 这层薄业务，不搬点赞、打赏、Kafka、搜索、OSS、多种 Sync 实现变体。
- 本仓库现有用户账号 CRUD 与缓存保留；账号现在用用户名密码登录，身份约定见已关闭的票，不要另起一套。
- 规划，不实现。中文。

## Decisions so far

- [作者身份如何进入 API](issues/01-author-identity.md): 短 JWT 访问令牌识别当前账号；不透明刷新令牌入库、可多条、退出作废当前条；用户名密码登录；读已发布不强制令牌；缺令牌 401，非作者制作稿 404。
- [创作者与读者的 HTTP 契约](issues/02-http-contract.md): `/api/v1/articles` 管制作稿，`/api/v1/published-articles` 管线上稿（含列表）；发布/隐藏为 POST 动作；响应带 author_id 与用户名；发布隐藏返回制作稿。
- [文章状态机与硬删除](issues/03-article-status-machine.md): 三态 unpublished/published/hidden；PATCH 只把制作稿打回 unpublished；未发布过的隐藏不插线上行；无硬删除。
- [发布同步的事务与缓存落点](issues/04-sync-transaction-and-cache.md): 文章关系型事务在 Dao 提交（ADR-0002）；只缓存线上稿且 key 隔离；时间为 datetime。
- [扁评论的操作面与隐藏后可见性](issues/05-comment-surface.md): 评论挂线上稿，可创建/列出/评论者删除；仅已发布可见；外键指向线上库；隐藏后再发布旧评仍在；不缓存。
- [登录、刷新与退出的契约](issues/06-login-refresh-logout.md): `/api/v1/auth` 登录/刷新/退出；创建账号必填密码；访问令牌 1 天、刷新 7 天且轮换；错凭据 401，停用 403。
- [标题、正文与评论的长度](issues/07-field-lengths.md): 去空白后非空；标题≤128，正文≤65535，评论≤1024；超限或空为 422。

## Not yet specified

## Out of scope

- 点赞、收藏、阅读计数、排行榜、打赏。
- Kafka、Elasticsearch、OSS、Mongo，以及 webook 里跨 Repository 重试、Canal 等同步变体；规格只需要同库两表、一次事务里完成发布同步。
- OAuth、第三方登录。
- 访问令牌黑名单（退出不立刻作废未到期的访问令牌）。
- 新登录挤掉其他设备的刷新令牌。
- 楼中楼评论、通用 `biz` 评论。
- 文章硬删除（下线只用隐藏）。
- 把账号解释成客户或员工。
- 在这张地图里改业务代码。
- 把规格再拆成实现任务（那是下一张地图或直接开工）。
