# 扁评论的操作面与隐藏后可见性

Type: grilling
Labels: wayfinder:grilling
Status: resolved

Blocked by: 01

## Question

评论是挂在已发布线上稿下的扁记录（一条评论、一个账号、正文、时间），不能回复评论。

还没锁的：

- 操作面：只创建 + 按文章列出，还是要改、删？谁可以删（评论者、文章作者、谁都行）？
- 文章尚未发布或已隐藏时，创建评论是否拒绝？列出评论是否随线上稿对读者不可见，作者自己看制作稿时能不能顺便看到评论？
- 评论是否必须引用线上库的 id（与制作稿同 id），外键落在哪张表，没有对应线上稿时是否禁止插入？
- 分页是否沿用账号列表的 offset/limit。

评论者身份消费 [作者身份如何进入 API](01-author-identity.md) 的约定。路径风格消费 [创作者与读者的 HTTP 契约](02-http-contract.md)：线上稿在 `/api/v1/published-articles`，本票只定评论挂在哪个资源下、有哪些动词，不重开文章 URL。

## Answer

评论挂在线上稿上：`POST/GET /api/v1/published-articles/{id}/comments`，`DELETE /api/v1/published-articles/{id}/comments/{comment_id}`。创建和删除必须带访问令牌；列出可匿名。没有 PATCH。只有写出该评论的当前账号能删，否则 404；文章作者无额外删除权。

只有线上稿存在且为已发布，才能列出或创建；否则 404。隐藏后再发布，旧评论仍在。制作稿侧不附带评论。外键指向线上库；没有对应已发布线上稿则禁止插入。分页与账号列表相同（offset/limit）。评论不走 Redis。
