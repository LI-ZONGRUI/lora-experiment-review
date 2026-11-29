# 小梨猫 LoRA 实验评审

v0.2 本地开发版。给出两个 LoRA 或 QLoRA 实验的记录，Skill 帮你判断：实验实际改变了什么？改善发生在哪些题上？现有证据能否把变化归因于预期变量？结论附原始文件、更新步与样本/题目 ID。只读对话评审，无运行时依赖。

## 拿什么来评审

从已有的配置、训练事件、逐题评测任意一部分开始。可以给路径、贴片段或混用 JSON、JSONL、CSV、表格和文本，无需权重。开始时说明 A/B、实验目标和预期指标；看不到的实际运行行为会标「未验证」。[数据与框架字段](skills/lora-experiment-review/references/inputs.md) · [完整微型输入](examples/case-01.md)

例如，在项目根目录运行 `codex` 开新会话，键入 `$`，选择 `lora-experiment-review` 并补全请求：

```text
$lora-experiment-review 请只读比较 examples/case-02.md 的 A/B。先核对训练是否逐步复现，再解释哪些评测题有变化，标出证据缺口。
```

Codex 的项目入口 `.agents/skills/lora-experiment-review` 是指向 `skills/lora-experiment-review/` 的相对符号链接。也可直接要求“读取 skills/lora-experiment-review/SKILL.md，按说明评审我指定的材料”，此方式可检查内容。报告开头写实验意图，之后依次为可比性、实际差异、结果与证据、下一步。可比性节单列训练、评测、证据完整性和结论可信度。

## 验证与版本

- v0.1 的三个虚构案例、[历史验收记录](examples/acceptance.md)及原始提交 `8faedf7` 保留。该记录描述当时的本地验收；之后 v0.1 已备份到私有 GitHub 仓库。
- v0.2 扩展到 15 例，另设自然触发和负对照。复验方法、判据和实测范围见[评测说明](evals/README.md)与[本轮结果](evals/results.md)。使用者安装时只需要技能目录。
- [确定性计算接口与测试向量](skills/lora-experiment-review/references/tools-contract.md)供后续 Python 实现使用。

## 分发计划

仓库目前私有，v0.2 分支仅在本地。待仓库公开并包含此版本后，第三方在自己的项目目录中使用以下安装模板（将用户名占位符换为发布者账号）：

```sh
npx skills add YOUR_GITHUB_USERNAME/lora-experiment-review --skill lora-experiment-review -a codex
```

第三方 GitHub 安装和其他 Agent 上的发现/调用尚未实测。详情见[发布路线图](ROADMAP.md)。[MIT 许可证](LICENSE)
