# 02: Dao 对外返回账号 DO，Service 不再接触 ORM

**What to build:** 创建、查询、分页、修改和删除用户账号时，Service 与 Repository 只传递账号 DO 或请求 Schema；调用方再也拿不到 ORM 实体。HTTP 响应 Schema 复用该 DO。账号 CRUD 的 HTTP 状态码和响应体与现在相同。

**Blocked by:** 01: 把 SQLAlchemy 与 Redis client 收到存储 client 目录.

**Status:** completed

- [x] 账号 DO 是 Schema 的一种，HTTP 账号响应直接复用它。
- [x] UserDao 同时接收 SQLAlchemy Session 与 Redis client；账号表读写走 Session。
- [x] Dao 的查询、新增、保存、删除返回或消费 DO / 请求 Schema，ORM 留在 Dao 内部。
- [x] UserService 事务测试用假 Repository 返回 DO，不再构造 ORM 用户实体。
- [x] API 调用方仍能完成创建、分页、按 ID 读取、部分修改和删除，契约不变。
