# LoRA 实验评审

[![打包与脚手架检查](https://github.com/LI-ZONGRUI/lora-experiment-review/actions/workflows/check.yml/badge.svg?branch=main&event=push)](https://github.com/LI-ZONGRUI/lora-experiment-review/actions/workflows/check.yml)
[![MIT 许可](https://img.shields.io/github/license/LI-ZONGRUI/lora-experiment-review)](LICENSE)
[![发布版本 v0.3.0-beta.2](https://img.shields.io/badge/release-v0.3.0--beta.2-blue)](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2)

[English](README.md)

在 Codex 中只读比较两组已有的 LoRA 或 QLoRA 运行记录。评审核对实际训练条件和逐题结果，引用文件、字段、更新步或样本 ID，并标出证据缺口。评审无需模型权重或 Python 环境。

**监督 token 总数相同，逐步训练条件仍可能不同。** 案例 02 的两组都监督了 5 个 token，在同一套两题评测中均得 1/2。逐步监督数却从 **[2, 3]** 变成 **[3, 2]**。[案例 02 输入](examples/case-02.md)

## 快速开始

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

- **RC 评测。** 六对 RC 同题对照全部打平，有无 Skill 各通过 18/18 条断言。使用 Skill 时，客户端记录的输入 token 增加 **19.1%**，输出 token 增加 **57.6%**。这两道题的结果不足以支持普遍的正确率提升。公开运行案例展示了逐步监督和逐题评分缺失时可以得出哪些结论。[评测与用量](evals/rc-results.md) · [公开运行案例](examples/public-run/)
- **轻量评审实验。** 原生 Codex、Beta.2、轻量候选三组在两个案例中各通过 **8/8** 条断言。相比 Beta.2，轻量候选的非缓存输入 token 减少 **19.1%**，输出 token 减少 **38.5%**。相比原生 Codex，本次尚未观察到足以抵消额外用量的收益。当前仍推荐 Beta.2。[完整实验报告](evals/adaptive-review-results.md)

## 参考资料

| 材料 | 内容 |
| --- | --- |
| [公开运行案例](examples/public-run/) | 从公开来源的材料追溯能够验证的结论。 |
| [候选版评测结果](evals/rc-results.md) | 本候选版的试验条件、实测结果及其局限。 |
| [评测方法](evals/README.md) | 输入、断言、盲评与技能路由。 |
| [Python 开发指南](docs/python-development.md) | 可选的标准库脚手架，以及留待贡献者实现的行为契约。 |

[Beta 发布说明](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2) · [版本记录](CHANGELOG.md) · [贡献指南](CONTRIBUTING.md) · [MIT 许可证](LICENSE)
