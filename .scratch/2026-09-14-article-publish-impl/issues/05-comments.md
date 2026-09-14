# 05: 读者可评论已发布线上稿

**What to build:** 读者能在已发布的线上稿下留言、列出留言；评论者能删掉自己写的那条。文章未对读者可见时不能评、也列不出；隐藏后再发布，旧评论还在。

**Blocked by:** 04: 作者可隐藏并再次发布

**Status:** resolved

- [x] `POST /api/v1/published-articles/{id}/comments` 需访问令牌；`GET` 同一路径可匿名列出；分页与账号列表相同。
- [x] `DELETE .../comments/{comment_id}` 仅评论者本人成功（204）；删别人的或乱 id 返回 404；文章作者无额外删除权。
- [x] 没有修改评论正文的接口；不能回复评论。
- [x] 线上稿不存在或不是已发布时，创建与列出均 404。
- [x] 外键指向线上库；评论去空白后 1–1024 字符，否则 422。
- [x] 隐藏后再发布，原先的评论仍可列出；评论不走 Redis。
- [x] 评论写入由 Dao 提交；响应含评论者用户名、不含邮箱。

## Answer

评论挂在线上稿上：需访问令牌 `POST /api/v1/published-articles/{id}/comments`，可匿名 `GET` 同一路径分页列出（offset/limit 与账号列表相同），`DELETE .../comments/{comment_id}` 仅写出该评论的当前账号成功（204），删别人的或乱 id 为 404。`CommentDao` 在同一事务里提交创建与删除；外键指向 `online_articles`，仅线上稿已发布时可插入或列出，否则 404。正文去空白后 1–1024 字符，否则 422。无 PATCH、不能回复。隐藏只改状态不删评论行，再发布后旧评论仍可列出；评论不走 Redis。响应含 `commenter_username`，不含邮箱。
