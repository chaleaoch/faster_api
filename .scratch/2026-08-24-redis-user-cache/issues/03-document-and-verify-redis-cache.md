# 03: 记录并验证 Redis 用户账号缓存

**What to build:** 让学习者只依据项目文档就能配置 Redis、启动应用、观察 cache-aside 和 TTL，并清楚区分普通自动化验证与显式真实 Redis 验证。

**Blocked by:** 01: 使用 Redis 缓存用户账号详情查询; 02: 在账号写入成功后同步 Redis 缓存.

**Status:** completed

- [x] 示例环境文件包含 Redis URL、TTL、连接超时和命令超时，且不包含真实凭据。
- [x] README 展示扩展后的依赖注入链，明确 MySQL 是唯一真相源、Redis 是可丢弃缓存。
- [x] README 解释 cache-aside 命中、未命中、创建/修改同步和删除失效流程。
- [x] README 提供启动 Redis 和查看带版本缓存 Key及 TTL 的可复制示例。
- [x] README 明确 Redis 故障 fail-open，且 `/ready` 仍只检查 MySQL。
- [x] 自动化测试、类型检查、Lint 和格式检查全部通过。
- [x] 真实 Redis 验证只作为调用者显式配置后的可选步骤，并与本次自动化验证结果分开说明。

## Comments

- 2026-08-24：自动化验收完成。`pytest` 40 项通过，`ruff check`、`ruff format --check` 和 `mypy app tests` 通过。
- 2026-08-24：本次未提供专用 Redis 配置，因此未执行真实 Redis 集成验证。
