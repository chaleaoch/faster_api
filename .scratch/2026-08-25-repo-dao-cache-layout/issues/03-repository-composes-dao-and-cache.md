# 03: Repository 组合 Dao 与 Cache，并承接 cache-aside

**What to build:** 按 ID 查询用户账号时，命中缓存不必访问 Dao；未命中则回源并写入快照；不存在不负缓存。创建/修改在事务提交成功后出现最新快照，删除提交成功后快照消失，提交失败缓存不变。Service 只依赖 Repository 与 Session，不再注入 Cache。分页仍直接读库。

**Blocked by:** 02: Dao 对外返回账号 DO，Service 不再接触 ORM.

**Status:** completed

- [x] UserService 构造不再接收 Cache；依赖注入把 Dao 与 Cache 组装进 Repository。
- [x] 按 ID 读取的 cache-aside 发生在 Repository：命中不访问 Dao，未命中回源并缓存存在的账号。
- [x] 不存在的账号不写缓存；分页、按用户名/邮箱查询和写路径加载不走 Cache。
- [x] 提交成功后 Repository 记住或忘记快照；提交失败不改变 Cache。
- [x] Cache 适配器仍 fail-open；普通测试不连接真实 Redis。
- [x] HTTP 单条查询、创建、修改、删除契约与 Redis 故障降级语义保持不变。
