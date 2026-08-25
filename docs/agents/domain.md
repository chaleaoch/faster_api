# 领域文档

工程技能探索代码库时，应按以下规则读取本仓库的领域文档。

## 开始探索前读取

- 根目录的 `CONTEXT.md`
- 如果根目录存在 `CONTEXT-MAP.md`，则读取它指向的、与当前任务有关的 `CONTEXT.md`
- `docs/adr/` 中与当前工作范围有关的 ADR
- 对于 multi-context 仓库，还应检查 `src/<上下文>/docs/adr/` 中的上下文级决策

如果上述文件不存在，直接继续执行，不报告缺失，也不预先建议创建。

`/domain-modeling` 技能会在领域术语或架构决策真正得到确认时，按需创建这些文件。该技能可由 `/grill-with-docs` 和 `/improve-codebase-architecture` 调用。

## 文件结构

本仓库采用 single-context 布局：

```text
/
├── CONTEXT.md
├── docs/adr/
│   ├── 0001-event-sourced-orders.md
│   └── 0002-postgres-for-write-model.md
└── src/
```

供识别其他仓库时参考，multi-context 布局以根目录存在 `CONTEXT-MAP.md` 为标志：

```text
/
├── CONTEXT-MAP.md
├── docs/adr/                          ← 系统级决策
└── src/
    ├── ordering/
    │   ├── CONTEXT.md
    │   └── docs/adr/                  ← 上下文级决策
    └── billing/
        ├── CONTEXT.md
        └── docs/adr/
```

## 使用术语表中的词汇

当输出内容需要命名领域概念时，例如任务标题、重构建议、假设或测试名称，应使用 `CONTEXT.md` 定义的术语，不要改用术语表明确排除的同义词。

如果需要的概念尚未出现在术语表中，应先判断：

- 是否正在创造项目实际并未使用的术语；如果是，重新考虑命名
- 是否确实存在领域知识缺口；如果是，记录下来交由 `/domain-modeling` 处理

## 标明与 ADR 的冲突

如果输出内容与现有 ADR 冲突，应明确指出，不能静默覆盖。例如：

> 与 ADR-0007（订单采用事件溯源）冲突，但由于……，值得重新讨论。
