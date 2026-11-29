# v0.3.0-beta.1 发布准备

本文保存首次公开发布前的准备和本地验证记录。当时状态为 `RELEASE_READY`，仓库为私有。现已公开发布，发布后验收以 GitHub Release 为准。[公开内容审计](beta-audit.md) · [公开 Release 验收](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.1#public-release-acceptance)

当前安装推荐 Beta.2，可在中文首页找到命令和样例。[当前快速开始](../README.zh-CN.md#快速开始)

这个 Beta 面向在 Codex 中进行项目级 LoRA / QLoRA 只读评审的用户。安装包含六个文件，包括技能入口、四份相对路径引用与 MIT 许可。输入和评审都可使用已有文本记录。Python 比较工具仍是供维护者开发的脚手架。macOS 有 Codex 的项目级安装和调用证据，其他环境的范围见兼容记录。[兼容记录](installation.md) · [变更说明](../CHANGELOG.md)

## 干净项目验收

在用于测试的空白父目录中执行。命令使用 Skills CLI 1.9.0，从发布标签安装项目级副本。

```sh
mkdir lora-beta-install-check
cd lora-beta-install-check
git init
DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 npx --yes skills@1.9.0 add LI-ZONGRUI/lora-experiment-review@v0.3.0-beta.1 --skill lora-experiment-review -a codex --copy -y
```

1. 核对项目内 `.agents/skills/lora-experiment-review/SKILL.md` 中的版本为 `0.3.0-beta.1`。确认同目录有 `LICENSE` 和四个参考文件，项目锁中有该技能。在标签对应的源码检出目录运行 `python3 checks/package.py --installed "/path/to/consumer/.agents/skills/lora-experiment-review"` 逐文件比对。
2. 为测试项目提供 [案例 02](../examples/case-02.md) 的副本，文件名为 `input.md`。新开 Codex，从 `$` 菜单选择 `lora-experiment-review`，要求只读评审两步监督量与逐题得分。验收预期是 A/B 的逐步计数为 `[2,3]` 与 `[3,2]`、总量均为 5、逐题结果与总分 1/2 均持平。保留真正发现和实际读入技能的证据。仅在已有权限和额度允许时进行这一项，缺少回执时保持调用未验证。
3. 关闭使用该技能的 Codex 会话，在同一消费项目卸载。检查技能目录已移除，锁文件不存在或已无该技能条目。重新打开 Codex 检查该项目来源的条目已消失。省略卸载的 Agent 筛选参数，避免已知的通用目录残留。

```sh
DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 npx --yes skills@1.9.0 remove lora-experiment-review -y
```

预发布本地检查用缓存的 Skills CLI 1.9.0，在全新 macOS 项目中复制安装版本 `0.3.0-beta.1`。六个文件逐字节通过比对，卸载后目标目录和锁记录均清除。Beta 在第二个独立项目的公开日志评审中实际读入已安装技能。随后又从公开 GitHub 标签完成了安装、Codex 发现、单次调用和卸载。[Beta 公开材料调用](../evals/beta/README.md) · [公开 Release 验收](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.1#public-release-acceptance)

## 历史发布清单

1. **核对公开范围。** 公开审计已只读确认现有私库的分支、标签、PR、Issues、Actions 运行与制品、Release 数量。正式公开前确认远端仍与该快照一致。GitHub 的可见性变更也会公开可见的 Actions 历史与日志。[公开内容审计](beta-audit.md) · [GitHub 可见性说明](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility)
2. **发布经审过的提交。** 把 Beta 提交放到选定公开仓库的默认分支，给同一提交打 `v0.3.0-beta.1` 标签并登记为 GitHub 预发布版本，使用变更日志的 Beta 说明。默认分支供无标签的快速安装使用，带标签的安装可复验确切版本。
3. **验收公开分发。** 从没有该技能的项目执行上方固定版本流程，记录下载、发现、调用、卸载各自实测结果。检查托管 CI 的三平台结果，并在 README 中保留未验证项。
