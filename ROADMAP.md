# Beta 之后的路线图

首个公开 Beta 的范围是 Codex 项目级安装和只读评审。发布及远程验收见 [Beta 发布清单](docs/beta-release.md)。

| 后续方向 | 交付与验收 |
| --- | --- |
| Quick Review 与 Deep Audit | Quick Review 从现有摘要快速定位关键差异与证据缺口。Deep Audit 在材料允许时核对逐步监督和逐题得分。设计两种模式的适用条件和明确的升级路径。 |
| 按需加载 | 只读取当前问题所需的训练、评测或格式参考。用缺失、冲突和污染案例检查精简后是否仍保留核心判断。 |
| Token 效率 | 复用同题配对设置，同时报告正确性、输入与输出 token 和耗时。先补能区分两臂能力的新盲题。公开的 13–15 用作回归。 |
| 更广环境验证 | 记录 Linux、Windows 和第二种 Agent 宿主的实际安装、发现、调用与卸载，再更新支持范围。 |

业务 Python 工具单独迭代。维护者可先实现 `compare_config` 的三项契约，再实现监督和评测计算。[Python 学习任务](docs/python-development.md) · [材料适配与脱敏方案](docs/adapters.md)
