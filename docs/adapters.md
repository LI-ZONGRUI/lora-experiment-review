# 四类运行材料怎样交给 Skill

指定 A、B 的已有文件、运行标识和要检验的问题即可。以下是对文本材料的只读支持范围。不同框架可以出现在同一组运行材料中。保存框架版本和自定义字段说明，才能正确理解日志口径。

| 来源 | 最小可交付材料 | 可核对的内容 | 常见缺口 |
| --- | --- | --- | --- |
| Hugging Face Transformers Trainer | 每组的 training_args 可读导出或启动配置、trainer_state.json。若有单独的 train_results.json 或 eval_results.json 一并附上 | global_step、epoch、log_history 中各行自身的 step、loss 或 eval_loss。区分区间日志、末步状态和全程均值 | 稀疏日志无法还原每一步。num_input_tokens_seen 是输入计数，不能直接当有效监督数。恢复训练另需加载事件和先前步号。[TrainerState 文档](https://huggingface.co/docs/transformers/main_classes/callback#transformers.TrainerState) |
| Hugging Face PEFT / LoRA / QLoRA | adapter_config.json，加实际加载的基座 revision、初始适配器或 checkpoint 标识。量化训练另附可读的量化配置或加载快照 | peft_type、base_model_name_or_path、r、lora_alpha、target_modules 等配置，以及所给快照的版本 | 适配器配置本身不能证明训练期间用到的权重版本、是否恢复优化器、量化类型或计算精度。仅有配置时就注明该层证据。[PEFT 检查点说明](https://huggingface.co/docs/peft/developer_guides/checkpoint) |
| Hugging Face TRL SFTTrainer | SFTConfig 可读导出、trainer_state.json 或标有步号的日志，另注明 packing、模板和 completion_only_loss / assistant_only_loss 等生效设置 | 区分日志区间 loss、eval_loss、mean_token_accuracy 与任务评分。num_tokens 是已处理 token 的累计口径 | 逐步监督数还需损失入口的有效标签、计数或等价证据。处理数相同仍可能掩码不同。DPO 等其他目标需另附目标与分母定义。[TRL SFT 指标](https://huggingface.co/docs/trl/sft_trainer#logged-metrics) |
| 自定义 PyTorch | JSONL、CSV 或文本均可，注明 run、成功更新、样本 ID 以及 loss 的 reduction。多卡、累积时注明 rank、微批、更新边界和局部/全局计数 | 能对齐步号、还原局部计数之和并检查损失口径时，报告差异步和完整覆盖范围 | 自定义事件名由作者解释；采样日志只覆盖已保存行。加权损失需另给权重与分母，缺失时保留原始观测。[PyTorch CrossEntropyLoss](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html) |

评测材料宜保留评测集版本、协议、检查点、题目 ID、各组分数和缺题标记。只有训练或验证 loss 时，仍可以做训练评审，任务表现应标「未验证」。仓库提供了合成的多文件格式示例与带许可的作者双运行示例。[合成材料](../evals/inputs/08/) · [公开运行](../examples/public-run/)

## 私人记录的本地脱敏验证方案

此方案供材料持有人在自己的受控环境执行。目前只验证了公开或合成材料，私人记录适配仍待实际验证。

1. **选两份最小切片。** 选一个已知差异更新和一个对照更新。留存运行代号、步号、rank、微批边界、有效 token 计数、loss 口径及相同评测题的得分；注明切片覆盖范围。用一张仅由持有人保管的对照表记下预期差异和缺项。
2. **在当地生成可配对的代号。** 跨 A、B 用同一套随机映射替换样本和评测 ID。核对位置或标签时，可在本地生成掩码、有效标签的带密钥摘要，明确摘要包含的顺序、长度和位置，并在两组采用同一算法。原始文本、token 序列、权重、机器路径、账号以及密钥留在持有人处。若只有计数，标签值相等仍是未验证。
3. **先查再交付。** 持有人检查字段白名单、自由文本与元数据，仅把确认可用的脱敏副本放入指定的评审目录。若不能向托管模型提供这些字段，只在获准的本地环境复核。报告只引用代号和证据文件。
4. **对照预期验收。** 复核报告是否定位预期差异步、识别覆盖边界、正确配对评测题。再用移除一个关键字段的副本复核是否降级为未验证。没有实际执行或没有原始持有人核对时，登记「未验证」。
