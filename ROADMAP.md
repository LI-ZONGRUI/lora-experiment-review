# 路线图

轻量评审实验已收口，开发进入冻结状态。公开推荐版本为 `v0.3.0-beta.2`。轻量候选暂不采用，`experiment/adaptive-review` 的 `93e1ca7` 保留为非正式发布的实验快照。[轻量评审实验报告](evals/adaptive-review-results.md)

如恢复开发，优先考虑以下两项。

1. **确定性计算工具**。先实现 `compare_config`，通过既有契约测试，再扩展到监督 token 与逐题评测计算。以明确的口径和可复核结果为验收标准。[Python 开发指南](docs/python-development.md) · [工具契约](skills/lora-experiment-review/references/tools-contract.md)
2. **真实用户场景验证**。用有公开许可的材料或经用户同意的脱敏记录，收集从安装、发现到首次审阅的实际障碍。验证配置和日志能否支持结论，记录用户仍需手工核验的步骤。Linux、Windows 和其他 Agent 宿主的调用结论随实际证据更新。[材料适配与脱敏方案](docs/adapters.md) · [验证范围](README.zh-CN.md#支持范围与验证)
