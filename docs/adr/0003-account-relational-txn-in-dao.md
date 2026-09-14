# 账号的同库关系型事务在 Dao 提交

Status: accepted（取代 [ADR-0001](0001-repository-dao-cache.md) 中账号路径「事务留在 Service」）

账号的创建、修改、删除与文章一样是同一 MySQL 上的关系型写入。决定不再让 UserService 持有 Session 做 commit/rollback，改由 Dao 开启和提交；用户名/邮箱唯一性预检查仍留在 Service。理由与 [ADR-0002](0002-article-relational-txn-in-dao.md) 相同：关系型 ACID 贴着存储适配，提交成功后再由 Repository 记或忘账号缓存，未提交数据不进 Redis。
