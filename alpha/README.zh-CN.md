# LoRA 实验评审 CLI

v0.4.0-alpha.1 公开试用版 · Python 包版本 `0.4.0a1` · [English](README.md)

Recorder 从受支持的 LoRA 训练中记录监督证据。Checker 按契约对比两份本地记录，给出判断及可复查的原始位置。核验只依赖 Python 标准库，CLI 在本地处理证据。

## 安装并核验示例

核验需要 CPython 3.9 或更新版本。以下命令适用于 POSIX shell。先建一个全新的虚拟环境，再安装从 [GitHub 预发布](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.4.0-alpha.1) 下载并校验的 wheel。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-index /path/to/lora_experiment_review-0.4.0a1-py3-none-any.whl
lora-experiment-review --version
```

从源码安装时，在仓库根目录执行 `python -m pip install ./alpha`。wheel 内含小型合成示例，核验无需安装运行时依赖。

```sh
lora-experiment-review example evidence
lora-experiment-review verify evidence/A.jsonl evidence/B.jsonl \
  --contract evidence/contract.json
```

示例命令创建或复用目标目录。三个目标文件中任一个已存在时，命令会退出并保留原文件。这组材料返回 `REFUTED`。在第 4 次提交的优化器更新中，样本 `4` 的零基目标位置 `3` 在 A 中对应标签 `7`，在 B 中对应标签 `11`。两份记录的第 12 行均含微批目标，第 13 行为更新记录。读取这两行即可复查反例。

```sh
for trace in evidence/A.jsonl evidence/B.jsonl; do
  printf '%s\n' "$trace"
  sed -n '12,13p;13q' "$trace"
done
```

`compare A.jsonl B.jsonl` 使用内置检查，核对样本顺序、更新边界、监督数量、位置、标签及实际 loss 分母。`verify` 获取你指定的契约和更新区间。两条命令默认输出紧凑 JSON 回执，含各项非零覆盖计数、可用反例及 `observed_committed_updates`。后者记录每组在契约窗口内观测到的首末提交，`src` 指向原始 JSONL。加 `--details` 可查看有限的分项见证和诊断。命令的第一个文件为 A，第二个为 B。

| 退出码 | 含义 |
| --- | --- |
| `0` | 核验已完成，读取回执中的 `state` 判断结果。 |
| `2` | 命令或输入错误，例如文件缺失、契约无效、格式不支持或训练依赖缺失。查看 stderr。 |

`VERIFIED` 表示指定范围内的受检主张有证据支持，`REFUTED` 提供反例，`UNKNOWN` 表示证据不足，`CONFLICT` 表示记录相互冲突。结论适用于契约指定窗口。普通 Trainer 汇总和计划配置缺少该格式所需的实际 loss 入口证据。JSONL 语法错误或重复键会给出原始文件和行号。详细见证以字符串保留精确的小数值。

## 记录 PEFT 训练证据

可选 `train` 依赖固定为 PyTorch 2.15.0、Transformers 5.22.1、PEFT 0.22.0 和 Accelerate 1.16.0。训练路径使用独立的 CPython 3.12 环境。在仓库根目录执行 `python -m pip install './alpha[train]'`。也可以在引号中将 `[train]` 加到本地 wheel 路径末尾。

此前实测的 Recorder 集成路径是 macOS arm64、CPython 3.12.14 上的全新单进程 CPU Trainer 运行，使用 GPT-2、PEFT LoRA、原生因果语言模型 loss 及 AdamW，精度为 float32，样本不使用 packing。其他版本与模型、GPU、AMP 自动跳步、packing、分布式、从检查点续训及长任务开销均待验证。

[最小训练示例](src/lora_experiment_review/train_example.py) 使用随机初始化权重和合成数据。也可以显式调用已安装的合成采集入口。

```sh
lora-experiment-review capture --arm A --output captured-A.jsonl
```

在受支持的训练脚本中，为每条样本提供一个稳定的整数 `evidence_id` 并由 Collator 原样传递，设置 `remove_unused_columns=False`，然后修改 Trainer 的导入与构造。两次运行引用相同样本及分词器版本时，使用相同的样本 ID 和词表身份。

```python
from lora_experiment_review.trainer import EvidenceTrainer

trainer = EvidenceTrainer(
    model=model,
    args=args,
    train_dataset=dataset,
    data_collator=collator,
    evidence_path="run-A.jsonl",
    evidence_vocab="tokenizer-revision-or-digest",
    capture_updates=4,
)
trainer.train()
```

Recorder 在已有 loss 归约器中观测有效目标及实际分母，最多观察 `capture_updates` 次更新尝试。用已观测的提交数核对实际完成的窗口。默认记录省略训练原文、输入序列和 logits。留下的目标 token ID、样本 ID 与位置依然可能暴露训练信息。分享记录、回执或交给 Agent 前，先审查内容。

## 可选 Codex Skill

确认 CLI 已在 `PATH` 上，再从源码树或源码分发包将 [SKILL.md](skills/claim-checker-review/SKILL.md) 复制到项目的 `.agents/skills/claim-checker-review/` 目录。Skill 使用紧凑回执回答自然语言问题，遇到需要复查的问题时再读取原始行。wheel 安装 CLI，可选 Skill 文件随源码分发。

## 已有盲测结果

冻结的开发阶段盲测使用两案和四场 Codex 会话，两组获得相同证据。原生组通过 **15/16** 条断言，工具组通过 **16/16**。工具组会话总耗时减少 **22.9%**，非缓存输入 token 减少 **19.8%**，输出 token 减少 **30.5%**。缓存输入增加 **36.7%**，总输入增加 **24.2%**。[试验范围与发布说明](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.4.0-alpha.1)

这些数字只描述冻结的两案对照。Alpha Skill 的实际会话表现、一般费用收益和大规模训练表现均待验证。Alpha wheel 和源码包通过 GitHub 提供，Beta.2 Skill 是独立发布版本。
