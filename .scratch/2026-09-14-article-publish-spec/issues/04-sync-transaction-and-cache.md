# 发布同步的事务与缓存落点

Type: grilling
Labels: wayfinder:grilling
Status: resolved

Blocked by:

## Question

发布要把制作稿 upsert 到线上库，同一 id，同一事务，成败一起。webook 把这段事务放在 Dao 里 `Begin/Commit`。本仓库 [ADR-0001](../../../docs/adr/0001-repository-dao-cache.md) 规定事务留在 Service：Service 只面对 Repository 与 Session，提交成功后再碰缓存。

发布同步的事务由谁开启、谁提交？Dao 还能否自己 `Begin`？隐藏若改两张表，是否走同一条事务边界？

线上稿要不要沿用账号那种按 id 的 Redis cache-aside？若要，发布与隐藏成功后如何记或忘快照？制作稿读要不要缓存？

若决定破 ADR-0001，必须写明为什么，并准备一条新 ADR；不能只在文章模块例外。时间字段跟本仓库的 `datetime` 还是跟 webook 的毫秒时间戳，一并在本票定，避免两套时间出现在同一规格里。

## Answer

文章的新建、PATCH、发布、隐藏：关系型事务由 Dao 开启并提交；Service 不再对这些操作 `commit`。发布/隐藏在同一事务里写需要写的表（未发布过的隐藏只改制作库）。这与账号路径无关，账号仍按 ADR-0001 在 Service 提交。原则见 [ADR-0002](../../../docs/adr/0002-article-relational-txn-in-dao.md)。

只对 `GET` 已发布线上稿做按 id 的 Redis cache-aside，key 必须带线上稿命名空间，不得与制作稿或账号 key 共用。制作稿不缓存，列表不缓存。Dao 提交成功后 Repository 才记住线上稿快照；隐藏成功后忘掉该 key。`PATCH` 制作稿不动线上稿缓存。

时间字段跟账号：`created_at` / `updated_at` 为 DateTime，不用 webook 的毫秒时间戳。
