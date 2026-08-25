# 01: 使用 Redis 缓存用户账号详情查询

**What to build:** 让 API 调用方重复按 ID 查询同一用户账号时可以命中 Redis；首次查询或 Redis 不可用时仍从 MySQL 得到与原来相同的结果，并完整展示异步 Redis Client、缓存适配器、UserService 和路由之间的依赖链。

**Blocked by:** None (can start immediately).

**Status:** completed

- [x] 应用通过环境配置创建一个共享的异步 Redis Client，并在 lifespan 结束时显式关闭。
- [x] Redis URL、账号缓存 TTL、连接超时和命令超时可配置，默认 TTL 为 60 秒。
- [x] 单条账号查询使用 cache-aside：命中返回缓存快照，未命中查询 MySQL 并缓存成功结果。
- [x] 缓存 Key 使用带版本的账号命名空间，缓存值是可读且可校验的 JSON。
- [x] 不存在的账号维持 404 且不写负缓存，分页查询不使用缓存。
- [x] Redis 读取失败或缓存 JSON 损坏时回源 MySQL，不改变既有 HTTP 契约。
- [x] `/ready` 继续只由 MySQL 决定，Redis 不可用不阻止应用启动或账号查询。
- [x] UserService seam 覆盖命中、未命中、404；缓存适配器 seam 覆盖 Key、JSON、TTL、损坏数据和 Redis 读取异常。
- [x] 生命周期测试验证共享 Redis Client 在应用关闭时释放，普通测试不连接真实 Redis。
