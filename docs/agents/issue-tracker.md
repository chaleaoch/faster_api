# Issue tracker：本地 Markdown

本仓库的任务和规格以 Markdown 文件形式保存在 `.scratch/` 中。

## 约定

- 每个功能使用一个目录：`.scratch/<日期>-<功能标识>/`
- 日期使用 `YYYY-MM-DD`
- 功能规格文件为 `.scratch/<日期>-<功能标识>/spec.md`
- 每个实现任务单独保存为 `.scratch/<日期>-<功能标识>/issues/<编号>-<任务标识>.md`
- 编号从 `01` 开始，不使用单个文件合并保存所有任务
- Triage 状态记录在任务文件顶部附近的 `Status:` 行中，状态值见 `triage-labels.md`
- 评论和对话记录追加到文件底部的 `## Comments` 标题下

## 当技能要求“发布到 issue tracker”时

在 `.scratch/<日期>-<功能标识>/` 下创建新文件；目录不存在时一并创建。

## 当技能要求“获取相关任务”时

读取用户指定路径或任务编号对应的文件。

## Wayfinding 操作

供 `/wayfinder` 使用。一个 **map** 文件对应多个任务子文件。

- **Map**：`.scratch/<日期>-<工作标识>/map.md`，保存 Notes、Decisions-so-far 和 Fog 内容
- **任务子文件**：`.scratch/<日期>-<工作标识>/issues/<编号>-<任务标识>.md`，编号从 `01` 开始，正文中记录问题
- `Type:` 记录任务类型：`research`、`prototype`、`grilling` 或 `task`
- `Status:` 记录执行状态：`claimed` 或 `resolved`
- **依赖阻塞**：在文件顶部附近使用 `Blocked by: NN, NN`；列出的任务全部变为 `resolved` 后，当前任务解除阻塞
- **Frontier**：扫描 `.scratch/<日期>-<工作标识>/issues/`，寻找仍开放、未阻塞且无人认领的任务；编号最小者优先
- **认领任务**：开始工作前，将 `Status:` 修改为 `claimed` 并保存
- **解决任务**：把答案追加到 `## Answer` 标题下，将 `Status:` 修改为 `resolved`，再把摘要和链接追加到 `map.md` 的 Decisions-so-far 中
