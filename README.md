# 小梨猫 LoRA 实验评审

v0.1 · 一个只读比较两组 LoRA 微调实验的 Codex Skill。它从实验假设出发，核对训练时实际改了什么，再用逐题得分判断任务表现。评审直接写在对话里。使用时只需已有记录，无需模型权重、训练环境或 Python 依赖。

## 准备哪些输入

可以把 A/B 写在同一个文件，也可以分别提供两组文件路径。[纸灯分架示例](examples/case-01.md) 给出了完整输入。

| 材料 | 示例里可以查到什么 |
| --- | --- |
| 实验意图和配置 | 只想改 T12 的架号。两组均使用 `paper-lamp@r1`、同一模板、LoRA rank 4 和学习率 0.001。 |
| 实际训练记录 | 按更新顺序列出 T11、T12 的输入、目标、损失入口的监督 token 数，以及每步平均训练 loss。 |
| 评测结果 | `lamp-check@1` 的 E11、E12 各有题目、参考答案、A/B 原始输出和得分，使用同一条整串匹配规则。 |

缺少逐步记录也可以评审，结论中会标出「未验证」。三个示例中的模型、样本、数值和评测输出均为独立编造的数据。

## 在本地 Codex 里试一次

1. 在终端进入本项目根目录，运行 `codex` 开启新会话。项目已含相对符号链接 `.agents/skills/lora-experiment-review`，指向 [Skill 正文](skills/lora-experiment-review/SKILL.md)。
2. 在输入框键入 `$`，从候选中选择 `lora-experiment-review`，然后补全下面的请求。

   ```text
   $lora-experiment-review 请只读评审 examples/case-02.md 里的 A/B 实验。给出结论，引用支持每个关键判断的记录。
   ```

3. 回复开头应写明实验意图，随后给出「可比性」「实际差异」「结果与证据」「下一步」。收到回复后，可打开[三例验收记录](examples/acceptance.md)核对步号、样本 ID 和逐题分数。

如需直接按说明试跑，可以告诉 Codex「请读取 `skills/lora-experiment-review/SKILL.md`，按其中说明评审 `examples/case-02.md`」。此方式适合检查评审内容。验证技能发现与显式调用时，请从新会话的技能候选中选择它。[Codex 技能发现与调用说明](https://learn.chatgpt.com/docs/build-skills)

## 从 GitHub 安装（公开后）

在要使用此 Skill 的项目目录执行以下命令，将 `YOUR_GITHUB_USERNAME` 替换为发布者的 GitHub 用户名。

```sh
npx skills add YOUR_GITHUB_USERNAME/lora-experiment-review --skill lora-experiment-review -a codex
```

当前版本处于本地审阅阶段，远程安装尚未实测。许可条款见 [MIT LICENSE](LICENSE)。
