---
name: claim-checker-review
description: 核验两份本地 LoRA SFT Recorder 证据的实验契约，解释紧凑回执、实际监督标签反例和 loss 分母。
---

使用已安装的 `lora-experiment-review`。若用户提供了对应材料和契约的现成回执，优先使用它。否则运行一次对应的本地核验。

```sh
lora-experiment-review verify A.jsonl B.jsonl --contract contract.json
lora-experiment-review compare A.jsonl B.jsonl
```

- 数值或契约问题直接依据 `state`、覆盖窗口、分项结果和反例回答。引用 `src` 及 `observed_committed_updates` 中的原始文件行。首末观测提交只证明端点，完整覆盖以 `step_records` 和分项覆盖为准。
- 已知需要分项见证时，首次调用就加 `--details`。已有对应见证时直接使用。用户要求复查原文时，只读取相关行和邻近微批。逐文件读到目标行后停止，例如 `sed -n '12,13p;13q' A.jsonl`。已有回执足够时直接引用，避免靠重读源码或整份轨迹重复计算。
- 保留 `UNKNOWN`、`CONFLICT` 及覆盖范围。具体契约通过无法推出整体训练等价、任务改进或因果。CLI 缺失或格式不支持时说明实际阻塞。
- 回执与目标 ID 保留在本地授权范围内。只有用户另行授权训练时才执行采集。
