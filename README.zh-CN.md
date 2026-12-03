# LoRA 实验评审

[![打包与脚手架检查](https://github.com/LI-ZONGRUI/lora-experiment-review/actions/workflows/check.yml/badge.svg?branch=main&event=push)](https://github.com/LI-ZONGRUI/lora-experiment-review/actions/workflows/check.yml)
[![MIT 许可](https://img.shields.io/github/license/LI-ZONGRUI/lora-experiment-review)](LICENSE)
[![Alpha.1 CLI](https://img.shields.io/badge/CLI-v0.4.0--alpha.1-blue)](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.4.0-alpha.1)
[![Beta.2 Skill](https://img.shields.io/badge/Skill-v0.3.0--beta.2-blue)](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2)

[English](README.md)

两次 LoRA SFT 实际训练的目标一样吗？即使监督 token 总数相同，某次优化器更新用到的标签也可能不同。LoRA 实验评审用实际运行记录核验这类实验主张。

- **Recorder（取证组件）** 在受支持的 Hugging Face Trainer + PEFT LoRA 路径上记录实际监督位置、目标 token ID、loss 分母和已提交的优化器更新。[Recorder 接入步骤](alpha/README.zh-CN.md#记录-peft-训练证据)
- **Checker（核验器）和独立 CLI** 按契约比较两份本地 Recorder JSONL，并在回执中指出原始记录。核验只依赖 Python 标准库，零模型调用。[试用 CLI](#alpha1-cli-快速开始)
- **可选 Codex Skill** 用于解释 Alpha CLI 回执。已有的 LoRA 或 QLoRA 配置、日志和评测结果，可用单独发布的 Beta.2 Skill 做只读评审。[Alpha Skill 接入步骤](alpha/README.zh-CN.md#可选-codex-skill) · [Beta.2 快速开始](#beta2-skill-评审已有记录)

## 一个可复查的反例

随包样例来自两次使用合成数据的小型 CPU Trainer + PEFT 运行。契约核验第 1–4 次已提交更新中的六项条件，其中包括目标标签一致性。

| 第 4 次已提交更新 | A | B |
| --- | --- | --- |
| 监督 token 数 | 5 | 5 |
| 实际 loss 分母 | 5 | 5 |
| 样本 `4` 零基位置 `3` 的目标 token ID | `7` | `11` |

**目标标签一致性（`supervision_labels`）判定为 `REFUTED`。** 监督数量和位置一致，改变的标签构成反例。两份原始记录的第 12 行可核对标签，第 13 行可核对提交。[契约](https://github.com/LI-ZONGRUI/lora-experiment-review/blob/v0.4.0-alpha.1/alpha/src/lora_experiment_review/data/contract.json) · [A 组记录](https://github.com/LI-ZONGRUI/lora-experiment-review/blob/v0.4.0-alpha.1/alpha/src/lora_experiment_review/data/A.jsonl#L11-L13) · [B 组记录](https://github.com/LI-ZONGRUI/lora-experiment-review/blob/v0.4.0-alpha.1/alpha/src/lora_experiment_review/data/B.jsonl#L11-L13) · [发布验收](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.4.0-alpha.1)

## Alpha.1 CLI 快速开始

以下命令适用于 POSIX shell，需要带 venv 和 pip 的 Python 3.9 或更新版本，以及 curl 和 shasum。命令下载并校验固定版本的 wheel，再在全新虚拟环境中安装。校验命令从同时覆盖源码包的清单中选取 wheel 对应行。

```sh
mkdir lora-alpha-demo
cd lora-alpha-demo
base=https://github.com/LI-ZONGRUI/lora-experiment-review/releases/download/v0.4.0-alpha.1
wheel=lora_experiment_review-0.4.0a1-py3-none-any.whl
curl -fL "$base/$wheel" -o "$wheel" &&
curl -fL "$base/SHA256SUMS" -o SHA256SUMS &&
awk -v wheel="$wheel" '$2 == wheel' SHA256SUMS | shasum -a 256 -c - &&
python3 -m venv .venv &&
.venv/bin/python -m pip install --no-index "$wheel" &&
.venv/bin/lora-experiment-review example evidence &&
.venv/bin/lora-experiment-review verify evidence/A.jsonl evidence/B.jsonl --contract evidence/contract.json
```

最后一条命令会输出紧凑的 JSON 回执。可查看 `state`、`counterexample` 及其中的 `src` 定位字段，再读本地两份记录对应的两行，复查目标标签及所属更新。

```sh
for trace in evidence/A.jsonl evidence/B.jsonl; do
  printf '%s\n' "$trace"
  sed -n '12,13p;13q' "$trace"
done
```

| 状态 | 在指定范围内的含义 |
| --- | --- |
| `VERIFIED` | 现有证据支持所有受检条款。 |
| `REFUTED` | 有反例推翻至少一项受检条款。 |
| `UNKNOWN` | 证据不足以得出结论。 |
| `CONFLICT` | 相关记录相互冲突。 |

退出码 `0` 表示成功产出核验结论，包括 REFUTED、UNKNOWN 和 CONFLICT。退出码 `2` 表示输入或命令错误，例如格式不支持或文件缺失。加 `--details` 查看有界见证。普通 Trainer 汇总缺少 CLI 所需的实际 loss 入口证据。

核验自己的 A/B 实验时，给 CLI 两份 Recorder JSONL 和一份契约，在契约中指定要检查的条件和已提交更新区间。[Alpha CLI 与 Recorder 指南](alpha/README.zh-CN.md)

**支持和隐私。** 独立核验已在 macOS arm64 的 CPython 3.9.6 和 3.12.14 上实测。可选 Recorder 已在 GPT-2、PEFT LoRA、原生 loss 和 AdamW 上验证，训练为全新单进程 CPU、float32、无 packing，训练依赖固定在实测版本。Linux 和 Windows 上的 CLI 安装、包括 GPU 在内的其他 Recorder 运行栈、AMP 自动跳步、packing、分布式、从检查点续训及长任务开销均待验证。轨迹可能含有目标 token ID、样本 ID 和位置，分享或交给 Agent 之前请检查轨迹和回执。[Alpha.1 预发布](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.4.0-alpha.1)

## Beta.2 Skill 评审已有记录

### 快速开始

准备可用的 Codex、Git、Node.js 22.20 或更新版，以及 curl。下列命令新建项目，安装固定 Beta 版本，并从同一公开标签下载案例 02 的合成输入。

```sh
mkdir lora-review-demo
cd lora-review-demo
git init --quiet
npx --yes skills@1.9.0 add LI-ZONGRUI/lora-experiment-review@v0.3.0-beta.2 --skill lora-experiment-review -a codex --copy -y
curl -fL --output input.md https://raw.githubusercontent.com/LI-ZONGRUI/lora-experiment-review/v0.3.0-beta.2/examples/case-02.md
```

在 Windows PowerShell 中，将这两条命令分别改用 `npx.cmd` 和 `curl.exe`。在 `lora-review-demo` 内新开 Codex 会话并发送以下提示词。

```text
$lora-experiment-review 请只读评审 input.md 的 A/B 运行。比较逐步监督 token 和任务得分，引用记录并标出未验证项。
```

### 评审输出示例

案例 02 的两组都监督了 5 个 token，在同一套两题评测中均得 1/2。逐步监督数从 **[2, 3]** 变成 **[3, 2]**。[案例 02 输入](examples/case-02.md)

| 评审部分 | 案例 02 的结论 |
| --- | --- |
| 可比性 | 两组评测共用题目和评分规则，逐步监督掩码有差异。 |
| 实际差异 | T21 的监督 token 从 2 变 3，T22 从 3 变 2，合计仍为 5。 |
| 结果与证据 | E21 两组均得 1 分，E22 两组均得 0 分，任务得分同为 1/2。训练 loss 另列。 |
| 下一步 | 对照样本处理到组批时的掩码。掩码变化的原因仍未验证。 |

上表整理自[案例 02 的既有评审记录](examples/acceptance.md)。以下另摘自一次独立 Beta Codex 会话对真实公开日志的评审。

> 材料可配对 **0 题**，任务评测全集题数未知，覆盖率未验证。

该组公开日志记录了汇总 loss 和耗时。评审将逐题任务质量标为未验证。[Codex 原答复](evals/beta/public-review.json) · [公开日志完整评审](examples/public-run/review.md)

## 评审自己的记录

先标明 A/B、计划改变的变量和任务指标。可以提供已有配置、训练事件和逐题评测的路径或片段，混用 JSON、JSONL、CSV 及可读表格。尽量保留稳定 ID、检查点、更新边界、标签掩码和评分规则。[输入指南](skills/lora-experiment-review/references/inputs.md) · [框架字段映射](docs/adapters.md)

答复先写实验意图，再依次给出**可比性、实际差异、结果与证据、下一步**。可比性分别交代训练条件、评测协议、证据完整性和结论可信范围。只有摘要时，评审会引述已报数值，说明验证逐步监督或逐题改善还缺哪些材料。

## 支持范围与验证

- **Beta 支持。** 在 Codex 中只读评审两组 LoRA 或 QLoRA，可从部分记录开始。评审直接使用给定文件。Python 模块是留给维护者实现的脚手架，Skill 无需运行这些模块。
- **macOS 已验证。** Beta.2 验证了公开标签安装及 Codex 项目级发现。此前的实际调用与卸载使用 Beta.1，调用材料为另一份合成的计数冲突案例。[Beta.2 验收](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2#release-acceptance) · [Beta.1 验收](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.1#public-release-acceptance) · [安装说明](docs/installation.md)
- **平台与能力边界。** Ubuntu、macOS 和 Windows 的打包和复制安装 CI 已通过。Linux 和 Windows 上的 Codex 发现与调用、其他 Agent 宿主的评审，以及跨框架版本或私人记录的适用性仍未验证。[发布 CI](https://github.com/LI-ZONGRUI/lora-experiment-review/actions/runs/46264511262)

## 基准评测

- **CLI 优先候选的历史盲测。** 两个合成案例共四场会话，两组拿到相同证据。原生 Codex 通过 **15/16** 条断言，工具组通过 **16/16**。工具组会话总耗时减少 **22.9%**、非缓存输入减少 **19.8%**、输出减少 **30.5%**，缓存输入增加 **36.7%**、总输入增加 **24.2%**。这些数字来自先前候选版，Alpha.1 的 Agent 表现、普遍费用收益和大规模训练表现仍待验证。[试验范围与发布说明](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.4.0-alpha.1)
- **RC 评测。** 六对 RC 同题对照全部打平，有无 Skill 各通过 18/18 条断言。使用 Skill 时，客户端记录的输入 token 增加 **19.1%**，输出 token 增加 **57.6%**。这两道题的结果不足以支持普遍的正确率提升。公开运行案例展示了逐步监督和逐题评分缺失时可以得出哪些结论。[评测与用量](evals/rc-results.md) · [公开运行案例](examples/public-run/)
- **轻量评审实验。** 原生 Codex、Beta.2、轻量候选三组在两个案例中各通过 **8/8** 条断言。相比 Beta.2，轻量候选的非缓存输入 token 减少 **19.1%**，输出 token 减少 **38.5%**。相比原生 Codex，本次尚未观察到足以抵消额外用量的收益。该 Skill 继续提供固定的 Beta.2 版本。[完整实验报告](evals/adaptive-review-results.md)

## 试用反馈

跑过样例或自己的 A/B 核验后，欢迎分享你从原始记录复查到的结论，或最先卡住的步骤。请只提供摘要或合成复现，原始轨迹、token ID 和训练数据留在本地。[填写 Alpha 试用反馈](https://github.com/LI-ZONGRUI/lora-experiment-review/issues/new?template=alpha-trial.md)

## 参考资料

| 材料 | 内容 |
| --- | --- |
| [公开运行案例](examples/public-run/) | 从公开来源的材料追溯能够验证的结论。 |
| [候选版评测结果](evals/rc-results.md) | 本候选版的试验条件、实测结果及其局限。 |
| [评测方法](evals/README.md) | 输入、断言、盲评与技能路由。 |
| [Python 开发指南](docs/python-development.md) | 可选的标准库脚手架，以及留待贡献者实现的行为契约。 |

[Beta 发布说明](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2) · [版本记录](CHANGELOG.md) · [贡献指南](CONTRIBUTING.md) · [MIT 许可证](LICENSE)
