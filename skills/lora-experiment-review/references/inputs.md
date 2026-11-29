# 怎样从现有训练记录取证

用用户指定的材料给运行命名 A、B。可以直接读 JSON 对象、JSONL 逐行记录、带表头的 CSV 或 Markdown 表格，不要求改名、转格式或补齐字段。先记实验意图，再为每个判断标出原文件、行号或 JSON 路径、运行、步号及样本 ID。下表中的英文名来自相应框架，日志导出器可另起名称。按实验所用的版本与实现核对含义。

|要核对什么|常见原始字段和文件|缺证据时仍能说什么|
|---|---|---|
|基础模型、LoRA|PEFT `adapter_config.json` 的 `base_model_name_or_path`、`revision`、`r`、`lora_alpha`、`lora_dropout`、`target_modules`、`rank_pattern`、`alpha_pattern`、`use_rslora`。另查实际加载的模型、分词器版本、模板、量化和可训练模块清单。|同一仓库名可指向不同权重。只有配置时写「声明相同」，实际加载版本或命中的模块标「未验证」。[PEFT LoRA](https://huggingface.co/docs/peft/package_reference/lora)|
|训练设置与更新|Trainer 的 `learning_rate`、`lr_scheduler_type`、`optim`、`seed`、`data_seed`、`per_device_train_batch_size`、`gradient_accumulation_steps`、`max_steps` 等。对照运行清单、版本与步日志。用 `trainer_state.json` 的 `global_step`、`log_history[].step` 定位记录。|配置可比到声明层；单条 `loss` 可覆盖整个日志区间。累计 `num_input_tokens_seen` 和 TRL 的 `num_tokens` 均无法单独证明逐步监督量。[Trainer](https://huggingface.co/docs/transformers/main_classes/trainer) · [TrainerState](https://huggingface.co/docs/transformers/main_classes/callback#transformers.TrainerState) · [TRL 指标](https://huggingface.co/docs/trl/sft_trainer#logged-metrics)|
|实际样本及顺序|从 dataloader 或 collator 实际消费记录取更新号、梯度累积微批号、数据并行 rank、本地槽位、样本 ID 和输入/目标内容或其同口径摘要。packing 时保留块内各原样本及切分边界。|文件行序和 shuffle 种子只能描述候选顺序。重复采样保留次数。跨 rank 并行消费按微批、rank、槽位作确定性展示，不推断跨卡的物理先后。|
|有效目标与归约|TRL 的 `assistant_only_loss`、`completion_only_loss`、`packing`、`max_length` 描述处理策略。核对送入 loss 的目标、ignore 值、实际边界掩码、非零权重和归约分母。记录 loss 定义、日志窗口、checkpoint。[TRL SFT](https://huggingface.co/docs/trl/sft_trainer) · [PyTorch CrossEntropyLoss](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html)|只有 `input_ids`、`attention_mask`、字符数、序列上限或窗口总量时，逐步监督量标「未验证」。仍可比较配置或已记录的窗口指标。|
|任务评测|评测集/切分版本、题目 ID、题面及参考答案或可核对的摘要、预测、得分、满分、评分规则与权重；记录所评 checkpoint 与生成设置。|仅有总分可转述作者报告的数值。缺题或同 ID 异题只讨论可对齐的共同子集并列覆盖数；规则不同的分数分列。|

## 每个更新步怎样计数

- 优先采用损失端导出的全局、逐更新有效目标数，核对它覆盖的微批和数据并行进程。其次从同一步真实的最终标签、掩码及 loss 定义核算。配置里的 batch 大小与累积步数只是上限，最后一个更新窗口可能不足；续训时先确认步号连续与是否真正更新成功。
- 标准因果语言模型中，位置 `i` 预测 `i+1`。逐序列从 `labels[..., 1:]` 按实际 `ignore_index` 计数。若 collator 已交付对齐后的 `shift_labels`，直接按其有效位置计数。packing 后按实现核对跨样本边界、截断、EOS、提示词与 padding 的最终掩码。不能对已移位目标再移一位，也不能把整个拼接块当作单一原始样本。[Transformers 梯度累积与 shift](https://huggingface.co/docs/transformers/grad_accumulation) · [TRL SFT](https://huggingface.co/docs/trl/sft_trainer)
- 累加同一次实际更新内所有微批、所有数据并行分片各自的有效目标数。每个本地分片只汇总一次，全局已归约的记录也只取一次。张量并行的副本不重复计入。若只有某一 rank，或日志未说明是 local 还是 global，报告证据覆盖范围；只有全局总量无法还原分步数。[PyTorch DDP](https://docs.pytorch.org/docs/stable/generated/torch.nn.parallel.DistributedDataParallel.html)
- 区分参与监督的位置**个数**、loss 的**分子**与实际归约的**分母**。例如加权交叉熵可按有效目标权重和作分母，零权重位置不贡献该项。辅助损失、不同 reduction 或日志窗口均可改变 loss 的可比性；只有定义匹配且有可加的分子、分母时才重算跨步微平均。[PyTorch CrossEntropyLoss](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html)

## 一条可复核的虚构记录

假定下面是用户指定的 `mini.jsonl` 第 1 行。字段由该导出器自定义，声明这里是单卡、单微批、未 packing 的完整实际更新。标准无权因果交叉熵使用未移位 labels，提示及 padding 已掩码。

```json
{"run":"A","update":1,"rank":0,"world_size":1,"micro":0,"ids":["train-c9"],"labels":[71,-100,84,85,-100],"ignore_index":-100}
```

可引用「`mini.jsonl:1`，A，更新 1，`train-c9`」：实际预测目标为 `[-100,84,85,-100]`，监督量为 2。只数原始 labels 中非 −100 的位置会得到 3。如果 B 仅提供 `num_input_tokens_seen=5`，B 的监督量和本步 B−A 均为「未验证」。未来计算工具的可选交换格式见 [工具契约](tools-contract.md)。
