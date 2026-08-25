# Repository、Dao、Cache 三分，事务留在 Service

教学 Demo 需要让人从目录和依赖一眼看出数据怎么走，而不是把 MySQL 访问叫 Repository、把 Redis 适配器挂在 Service 上。决定：Service 只面对 Repository 与 Session；Repository 组合 Dao 与 Cache；Dao 适配存储（可挂多个 client，含关系型与非关系型）；Cache 是可丢弃加速层。账号 DO 是 Schema 的一种并给 HTTP 复用。事务仍由 Service 提交/回滚，提交成功后再让 Repository 同步缓存——这样「一个业务操作一个事务」和「未提交数据不进 Redis」同时成立。
