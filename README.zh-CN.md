# 小梨猫 LoRA 实验评审

[English](README.md)

给出两组 LoRA 或 QLoRA 微调记录，评审会核对实际训练条件、逐题得失，以及已有证据能否支持你对结果的解释。每个关键判断都可回到文件、字段、更新步或样本 ID。评审直接在 Agent 对话中完成，无需权重或 Python 环境。

## 试一次评审

在候选版（`0.3.0-rc.1`）的仓库根目录打开 Codex，从 `$` 菜单选择 `lora-experiment-review`，输入以下请求。如果要在自己的实验项目里使用，可以先安装项目级副本。[项目安装与宿主验证](docs/installation.md)

```text
$lora-experiment-review 请评审 examples/case-02.md 中的 A 和 B。B 是否复现了 A 的训练更新和逐题得分？请引用记录，并指出哪些问题仍未验证。用中文回答。
```

这个例子中，两组都监督了 5 个 token，得分都是 1/2。但在第 1 步 B 对 T21 多监督一个 token，第 2 步又对 T22 少监督一个 token。逐题得分复现了，训练条件仍有差异。[示例输入](examples/case-02.md)

待仓库公开且包含此候选版后，将下方占位符替换为发布者用户名，在目标项目内运行。远程安装尚未实测。

```sh
npx skills add YOUR_GITHUB_USERNAME/lora-experiment-review --skill lora-experiment-review -a codex
```

## 评审自己的记录

先标明 A/B、计划改变的变量和任务指标。可以提供已有配置、训练事件和逐题评测的路径或片段，混用 JSON、JSONL、CSV 及可读表格。尽量保留稳定 ID、检查点、更新边界、标签掩码和评分规则。[输入指南](skills/lora-experiment-review/references/inputs.md) · [框架字段映射](docs/adapters.md)

答复先写实验意图，再依次给出**可比性、实际差异、结果与证据、下一步**。可比性分别交代训练条件、评测协议、证据完整性和结论可信范围。只有摘要时，评审会引述已报数值，说明验证逐步监督或逐题改善还缺哪些材料。

## 案例与验证

macOS Codex 已跑完 24 个会话。六对同题对照中，有无 Skill 两臂各通过 18/18 条断言；这个样本上使用 Skill 消耗了更多输入和输出 token，得分持平。公开 LoRA 双运行示例另展示了只有汇总指标时，为什么无法从接近的验证 loss 推出逐题任务质量。macOS Codex 的项目级安装与调用已实测；原生 Linux、Windows 及第二宿主的实际评审仍未验证。[完整结果](evals/rc-results.md)

| 材料 | 内容 |
| --- | --- |
| [公开运行案例](examples/public-run/) | 从公开来源的材料追溯能够验证的结论。 |
| [候选版评测结果](evals/rc-results.md) | 本候选版的试验条件、实测结果及其局限。 |
| [评测方法](evals/README.md) | 输入、断言、盲评与技能路由。 |
| [Python 开发指南](docs/python-development.md) | 可选的标准库脚手架，以及留待贡献者实现的行为契约。 |

本候选版在本地开发，已有 GitHub 备份为私有仓库。安装记录区分文件复制、宿主发现与实际调用。[安装状态](docs/installation.md) · [版本记录](CHANGELOG.md) · [贡献指南](CONTRIBUTING.md) · [MIT 许可证](LICENSE)
