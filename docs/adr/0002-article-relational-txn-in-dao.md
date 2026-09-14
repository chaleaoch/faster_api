# 文章的同库关系型事务在 Dao 提交

文章的新建、保存、发布、隐藏都是同一 MySQL 上的关系型写入（发布/隐藏还跨制作库与线上库），事务由 Dao 开启和提交；Service 与 Repository 不接收 Session。这打破 [ADR-0001](0001-repository-dao-cache.md)「事务留在 Service」对文章路径的约束：关系型 ACID 贴着存储适配，Saga 这类软事务才留在 Service。提交成功后，仍由 Repository 记或忘线上稿缓存。当时账号路径仍按 ADR-0001；后来由 [ADR-0003](0003-account-relational-txn-in-dao.md) 对齐。
