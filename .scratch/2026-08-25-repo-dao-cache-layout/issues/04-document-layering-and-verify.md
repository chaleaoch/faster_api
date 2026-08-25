# 04: 记录分层决策并完成整体验证

**What to build:** 学习者只依据文档就能理解 API → Service → Repository → Dao/Cache、存储 client 目录、DO 复用、事务在 Service、MySQL 真相源与 Redis 可丢缓存。ADR 记录为何这样分层。自动化测试、类型检查和格式检查全部通过。

**Blocked by:** 03: Repository 组合 Dao 与 Cache，并承接 cache-aside.

**Status:** completed

- [x] ADR 说明 Repository / Dao / Cache 三分、Dao 可挂多个存储 client、事务留在 Service。
- [x] 项目文档描述依赖链、client 目录、cache-aside 与写后同步，以及 `/ready` 仍只检查 MySQL。
- [x] `pytest`、`ruff check`、`ruff format --check` 和 `mypy app tests` 通过。
- [x] 未提供专用 MySQL/Redis 时不连接外部服务，并与自动化结果分开说明。

## Comments

- 2026-08-25：自动化验收完成。`pytest` 40 项通过，`ruff check`、`ruff format --check` 和 `mypy app tests` 通过。
- 2026-08-25：本次未提供专用 MySQL/Redis 配置，因此未执行真实外部服务集成验证。
- 2026-08-25：工作区不是 git 仓库，未创建 commit。
