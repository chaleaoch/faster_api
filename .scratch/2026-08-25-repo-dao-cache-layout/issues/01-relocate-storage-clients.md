# 01: 把 SQLAlchemy 与 Redis client 收到存储 client 目录

**What to build:** 学习者打开项目时，能在同一类存储 client 目录下分别找到 SQLAlchemy 会话/引擎和 Redis client；应用仍能启动，就绪检查仍只 ping MySQL，关闭时仍释放 Redis。HTTP 账号契约与现有测试在更新导入后保持绿色。

**Blocked by:** None (can start immediately).

**Status:** completed

- [x] SQLAlchemy 的 Engine、Session 和元数据位于关系型存储 client 下。
- [x] Redis client 协议与构造位于非关系型存储 client 下。
- [x] `/ready` 仍只由 MySQL 决定；应用关闭仍关闭共享 Redis client。
- [x] 现有自动化测试在导入更新后通过，不连接真实 MySQL 或 Redis。
