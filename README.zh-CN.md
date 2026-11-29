# 小梨猫 LoRA 实验评审

[English](README.md)

给出两组 LoRA 或 QLoRA 微调记录，评审会核对实际训练条件、逐题得失，以及已有证据能否支持你对结果的解释。每个关键判断都可回到文件、字段、更新步或样本 ID。评审直接在 Agent 对话中完成，无需权重或 Python 环境。

## 试一次评审

在 `0.3.0-beta.1` 的仓库根目录打开 Codex，从 `$` 菜单选择 `lora-experiment-review`，输入以下请求。如果要在自己的实验项目里使用，可以先安装项目级副本。[项目安装与宿主验证](docs/installation.md)

```text
$lora-experiment-review 请评审 examples/case-02.md 中的 A 和 B。B 是否复现了 A 的训练更新和逐题得分？请引用记录，并指出哪些问题仍未验证。用中文回答。
```

这个例子中，两组都监督了 5 个 token，得分都是 1/2。但在第 1 步 B 对 T21 多监督一个 token，第 2 步又对 T22 少监督一个 token。逐题得分复现了，训练条件仍有差异。[示例输入](examples/case-02.md)

仓库公开且默认分支包含 Beta 后，在目标项目内运行下列命令。GitHub 安装待实测。

```sh
npx skills add LI-ZONGRUI/lora-experiment-review --skill lora-experiment-review -a codex --copy
```

## 评审自己的记录

先标明 A/B、计划改变的变量和任务指标。可以提供已有配置、训练事件和逐题评测的路径或片段，混用 JSON、JSONL、CSV 及可读表格。尽量保留稳定 ID、检查点、更新边界、标签掩码和评分规则。[输入指南](skills/lora-experiment-review/references/inputs.md) · [框架字段映射](docs/adapters.md)

答复先写实验意图，再依次给出**可比性、实际差异、结果与证据、下一步**。可比性分别交代训练条件、评测协议、证据完整性和结论可信范围。只有摘要时，评审会引述已报数值，说明验证逐步监督或逐题改善还缺哪些材料。

## 支持范围与验证

- **Beta 支持。** 在 Codex 中只读评审两组 LoRA 或 QLoRA，可从部分记录开始。评审直接使用给定文件。Python 模块是留给维护者实现的脚手架，Skill 无需运行这些模块。
- **macOS 已验证。** 项目级复制安装、发现、调用和卸载。24 个会话和技能发现清单属于 RC 1。Beta 用两份原答复做了离线回归，并在独立会话中用安装副本评审了一组公开日志。[安装证据](docs/installation.md) · [Beta 验收](evals/beta/README.md)
- **初步证据。** 六对 RC 同题对照全部打平，有无 Skill 各通过 18/18 条断言。使用 Skill 时，客户端记录的输入 token 增加 **19.1%**，输出 token 增加 **57.6%**。这两道题的结果不足以支持普遍的正确率提升。公开运行案例展示了逐步监督和逐题评分缺失时可以得出哪些结论。[评测与用量](evals/rc-results.md) · [公开运行案例](examples/public-run/)
- **未验证。** GitHub 安装、原生 Linux 与 Windows、第二种 Agent 宿主的评审表现，以及跨框架版本或私人记录的适用性。

| 材料 | 内容 |
| --- | --- |
| [公开运行案例](examples/public-run/) | 从公开来源的材料追溯能够验证的结论。 |
| [候选版评测结果](evals/rc-results.md) | 本候选版的试验条件、实测结果及其局限。 |
| [评测方法](evals/README.md) | 输入、断言、盲评与技能路由。 |
| [Python 开发指南](docs/python-development.md) | 可选的标准库脚手架，以及留待贡献者实现的行为契约。 |

[Beta 版本与验收说明](docs/beta-release.md) · [版本记录](CHANGELOG.md) · [贡献指南](CONTRIBUTING.md) · [MIT 许可证](LICENSE)
