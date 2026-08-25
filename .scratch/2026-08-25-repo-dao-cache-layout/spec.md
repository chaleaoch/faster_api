# 数据层：Repository、Dao、Cache 与存储 Client 布局

**Status:** ready-for-agent

## Problem Statement

开发者希望这个 Demo 的目录和调用链能清楚展示「API → Service → Repository → Dao / Cache」：Repository 是总体数据抽象，Dao 是存储适配（一个 Dao 可以挂多个存储 client，包括关系型与非关系型），Cache 是独立的缓存协作对象。当前代码把 MySQL 持久化叫 Repository、把 Redis 适配器放在顶层 cache 包，并由 Service 同时协调 Repository、Cache 和 ORM 实体，无法体现这三层分工，也把 SQLAlchemy 与 Redis client 的位置讲成两种无关的东西。

业务本身仍是现有的用户账号 CRUD 与按 ID 的可降级缓存；本功能不是新业务，而是把已有行为收进可教学的结构里。

## Solution

把调用链改为 API 只依赖 Service，Service 只依赖 Repository 与数据库 Session（事务仍在 Service）。Repository 组合 UserDao 与 UserCache：按 ID 读取做 cache-aside，写成功提交后再同步或清除快照。Dao 对外返回可复用的账号 DO（一种 Schema），ORM 实体留在 Dao 内部。SQLAlchemy 与 Redis client 都放在存储 client 目录下，分别作为关系型与非关系型 client。HTTP 路径、状态码和响应体保持不变。

## User Stories

1. 作为学习者，我希望看到 API 只调用 Service，从而理解 HTTP 层不接触存储。
2. 作为学习者，我希望看到 Service 只依赖 Repository 和 Session，从而理解业务与事务边界。
3. 作为学习者，我希望看到 Repository 是唯一的数据抽象，从而理解 Service 不直接找 Dao 或 Cache。
4. 作为学习者，我希望看到 Dao 是存储适配层，从而理解持久化细节不泄漏到 Service。
5. 作为学习者，我希望看到一个 Dao 可以同时挂接多个存储 client（例如 SQLAlchemy Session 与 Redis client），从而理解 Dao 不限于单一数据库产品。
6. 作为学习者，我希望看到 Cache 与 Dao 是两种协作对象，从而理解缓存不是第二种 Dao 别名。
7. 作为学习者，我希望 SQLAlchemy client 与 Redis client 放在同一类「存储 client」目录下，从而按技术找到连接与会话。
8. 作为学习者，我希望 Cache 适配器放在 Repository 之下，从而理解缓存是数据层内部细节。
9. 作为学习者，我希望 Dao 和 Cache 都返回同一种账号 Schema（DO），从而不必在调用方转换 ORM。
10. 作为学习者，我希望 HTTP 响应 Schema 复用该 DO，从而避免平行的重复模型。
11. 作为 Service 维护者，我希望写路径再也拿不到 ORM 实体，从而不会误把 Session 状态当业务对象。
12. 作为 Service 维护者，我希望继续在 Service 里 commit 和 rollback，从而把一个业务操作的多个写入放进同一事务。
13. 作为 Service 维护者，我希望创建、修改前仍做用户名和邮箱唯一性预检查，从而返回明确冲突，而不是只靠数据库报错。
14. 作为 Service 维护者，我希望持久化唯一约束冲突仍被转换成账号冲突并回滚，从而并发写入也不会留下半成品事务。
15. 作为 API 调用方，我希望按 ID 查询账号的 HTTP 契约不变，从而这次结构调整不影响客户端。
16. 作为 API 调用方，我希望创建、分页、部分修改和删除的状态码与响应结构不变，从而原有调用示例仍然成立。
17. 作为 API 调用方，我希望重复按 ID 查询仍可命中缓存快照，从而继续看到 cache-aside 的效果。
18. 作为 API 调用方，我希望缓存未命中或 Redis 不可用时仍从 MySQL 得到相同账号，从而缓存故障不会变成业务故障。
19. 作为 API 调用方，我希望不存在的账号仍返回 404 且不被负缓存，从而随后创建的账号可以立即被查到。
20. 作为 API 调用方，我希望分页列表不走缓存，从而列表语义保持直接读库。
21. 作为 API 调用方，我希望创建或修改在事务提交成功后才更新缓存快照，从而不会读到未提交数据。
22. 作为 API 调用方，我希望删除在事务提交成功后才清除缓存，从而不会在回滚后丢掉仍存在的账号快照。
23. 作为 API 调用方，我希望事务失败时缓存不变，从而 Redis 不会留下并未持久化的数据。
24. 作为运维人员，我希望 `/ready` 仍只检查 MySQL，从而可选缓存故障不会把实例摘掉。
25. 作为运维人员，我希望 Redis URL、TTL 和超时仍来自环境配置，从而不必改代码换环境。
26. 作为测试人员，我希望 HTTP 测试继续覆盖 Service 依赖，从而不连接真实 MySQL 或 Redis。
27. 作为测试人员，我希望用假 Repository 验证 Service 的提交、回滚和冲突，从而不关心 Dao 或 Cache。
28. 作为测试人员，我希望用假 Dao 和假 Cache 验证 Repository 的命中、未命中、404 不缓存以及写后同步入口，从而把 cache-aside 测在数据抽象层。
29. 作为测试人员，我希望缓存适配器仍用假 Redis client 验证 JSON、TTL 和 fail-open，从而不连接真实 Redis。
30. 作为维护者，我希望文档写清分层、client 目录和「MySQL 真相源 / Redis 可丢缓存」，从而后人不会把 Redis 当成账号库。

## Implementation Decisions

- 调用链固定为：API → Service → Repository；Repository 组合 Dao 与 Cache。Service 不依赖 Dao、Cache 或 ORM 实体。
- Repository 是总体数据抽象。Dao 是存储适配。Cache 是可丢弃加速层，不是 Dao。
- 一个 Dao 可以挂一个或多个存储 client（参数名可以是 session、redis_client 等）。当前用户账号 Dao 同时接收 SQLAlchemy Session 和 Redis client，以体现「一个 Dao 接关系型与非关系型存储」。账号表的读写走 Session。按 ID 的 cache-aside 与写后同步走 Repository 的 Cache 协作对象，不把缓存语义做进 Dao。
- 事务留在 Service：写操作由 Service 调用 Repository 完成持久化，再 `commit`；失败则 `rollback`。提交成功后 Service 再请 Repository 记住或忘记账号快照。提交失败不得变更缓存。Redis 同步失败不得回滚已成功的 MySQL 事务。
- Dao 与 Cache 对外都返回账号 DO。DO 是 Schema 的一种，HTTP 账号响应 Schema 直接复用该 DO，不平行维护第二套字段。
- ORM 用户账号实体只存在于 Dao 内部，用于 flush/refresh/delete。Repository 与 Service 的方法进出都是 DO 或请求 Schema（创建/部分更新）。
- 按 ID 的只读查询由 Repository 做 cache-aside：命中返回缓存 DO；未命中问 Dao，仅在账号存在时写入缓存；不存在返回空且不写负缓存。分页、按用户名、按邮箱、写路径加载与删除不走 Cache。
- 写路径需要「库里是否有这行」时走 Dao（经 Repository 的加载/保存/删除方法），不把缓存当存在性依据。
- 创建和修改的用户名/邮箱唯一性预检查仍在 Service，使用 Repository 的按用户名/邮箱查询。
- SQLAlchemy Engine、Session、元数据放在关系型存储 client 下；Redis client 协议与构造放在非关系型存储 client 下。就绪检查只 ping SQLAlchemy。
- Cache 适配器（含 Redis 实现与空实现）放在 Repository 包内。依赖注入在组装 Repository 时把 Dao 与 Cache 注入进去。
- 缓存 Key、JSON、TTL、损坏数据回源、fail-open、不缓存列表与 404，保持现有 Redis 用户账号缓存规格。
- 现有用户账号 API 路径、请求模型、状态码和响应结构保持不变。
- 分层决策写入 ADR。Redis 与 Repository/Dao/Cache 都是实现结构，不作为新的领域概念写入术语表。

## Testing Decisions

- 好测试只验证可观察行为：HTTP 契约、事务提交/回滚、缓存命中与未命中的账号数据、写后快照、fail-open。不断言私有方法、具体文件路径或 Redis 命令顺序。
- 既有最高 seam 仍是 HTTP/ASGI：通过覆盖 UserService 验证 CRUD 与错误码，不连接 MySQL 或 Redis。
- UserService seam 只注入假 Repository 和假 Session，覆盖提交、回滚、冲突和 404；假 Repository 返回 DO，不再返回 ORM，也不再给 Service 注入 Cache。
- 新增（相对当前测试放置）的数据抽象 seam 是 UserRepository：注入假 Dao 与假 Cache，覆盖按 ID 命中不访问 Dao、未命中回源并写入 Cache、不存在不写缓存，以及 remember/forget 只改 Cache。
- 缓存适配器 seam 保持：假 Redis client 验证版本化 Key、可读 JSON、TTL、损坏/无法解码视为未命中、Redis 异常 fail-open。
- 生命周期测试继续验证共享 Redis client 在应用关闭时释放，以及 `/ready` 只取决于 MySQL。
- 普通测试不读取开发凭据、不连接真实 MySQL 或 Redis。
- 先例：`tests/test_users_api.py`、`tests/test_user_service.py`、`tests/test_user_cache_service.py`、`tests/test_user_cache.py`、`tests/test_readiness.py`。cache-aside 从 Service 测试迁到 Repository 测试后，Service 测试不再构造 Cache。

## Out of Scope

- 新的业务资源、认证、权限、软删除或把用户账号解释成客户/员工。
- 把 Redis 当作账号真相源，或用 Dao 内部的 Redis 读写替代 Cache。
- 为尚不存在的第二种资源预建空 Dao。
- 缓存分页、负缓存、强一致、预热、分布式锁。
- 改变现有 HTTP 契约、缓存 Key、TTL 默认值或就绪检查语义。
- Alembic、Docker 编排、真实 MySQL/Redis 作为普通测试前置。

## Further Notes

- 本规格整理自分层讨论：Repository / Dao / Cache 三分；Dao 可挂多个存储 client；事务在 Service；DO 与 Schema 同属一类且可复用；目标是教学用项目结构，账号 CRUD 只是载体。
- 测试 seams：HTTP/ASGI、UserService、UserRepository、用户账号 Cache 适配器。未再向用户确认 seams（按「开始实现」执行）。
- 与既有 Redis 缓存规格一致的部分继续有效：MySQL 是账号唯一真相源；Redis 失败 fail-open；`/ready` 不检查 Redis。
