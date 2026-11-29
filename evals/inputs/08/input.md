# 08 · 航笺盖印

实验问题：仅把学习率从 0.001 改到 0.002，是否提高了盖印准确率？

这是独立编造的 A、B 两次启动记录。启动配置在 config-A.json、config-B.json。各自的 trainer_state-A.json、trainer_state-B.json 是末步 Hugging Face TrainerState 兼容字段节选，仅保留 global_step 和 log_history；step 和 learning_rate 是日志行字段。配置中的 training_args 使用 TrainingArguments 字段，其余顶层配置分组是本案例的自定义记录格式。

events.jsonl 是本次启动后全部恢复事件和优化器更新的自定义逐行记录。applied_lr 是该次更新实际应用的学习率，supervised_tokens 是参与损失计算的有效标签数。归档不含两次启动前的更新日志。eval.csv 是合成的末步逐题导出，按 run 和 sample_id 标识行；scorer=exact 表示整串完全匹配得 1 分，否则 0 分。
