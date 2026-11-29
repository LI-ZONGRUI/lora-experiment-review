# 公开运行 · 两种微批与梯度累积分配

A 是 batch2-acc16，B 是 batch4-acc8。didilili 发布了这两次单卡 LoRA 实验的独立配置、运行日志和结果，各有一条具名汇总记录。两组均训练 Qwen/Qwen3-0.6B 做关键词提取。案例的训练数字来自作者运行，不需要下载权重或数据。版本固定在 `fe3981812b959f4b0d17b04accff140ba39ed261`。[作者提交](https://github.com/didilili/ai-agents-from-zero/commit/fe3981812b959f4b0d17b04accff140ba39ed261) · [作者对实验的说明](https://github.com/didilili/ai-agents-from-zero/blob/fe3981812b959f4b0d17b04accff140ba39ed261/%E6%A1%88%E4%BE%8B%E4%B8%8E%E6%BA%90%E7%A0%81-4-%E5%BE%AE%E8%B0%83/README.md)

**本地复核。** 在 Codex 中指定 `$lora-experiment-review`，只读本目录的 `input/`，询问「从 A 的微批 2、累积 16 改为 B 的微批 4、累积 8，耗时和任务质量各能得到什么结论？」完成后可与本例的四节评审对照。该评审基于公开记录，未重跑训练。[输入材料](input/) · [评审记录](review.md)

## 材料与字段映射

下表的 SHA-256 是固定提交中**源文件完整原始字节**的摘要。两份原样保留的 JSON 可以直接与表中指纹比对。配置与汇总的本地副本只保留下文列明的字段，不应拿其本地摘要与完整源文件比较。

| 上游原件 | 文件 SHA-256 |
| --- | --- |
| [A 配置](https://github.com/didilili/ai-agents-from-zero/blob/fe3981812b959f4b0d17b04accff140ba39ed261/%E6%A1%88%E4%BE%8B%E4%B8%8E%E6%BA%90%E7%A0%81-4-%E5%BE%AE%E8%B0%83/results/batch-comparison/batch2-acc16/config.yaml) | `0a001f66a92cc19fbab39a65f8fa4d7adc1cd55d15b4ad6ff7577b77124d738c` |
| [B 配置](https://github.com/didilili/ai-agents-from-zero/blob/fe3981812b959f4b0d17b04accff140ba39ed261/%E6%A1%88%E4%BE%8B%E4%B8%8E%E6%BA%90%E7%A0%81-4-%E5%BE%AE%E8%B0%83/results/batch-comparison/batch4-acc8/config.yaml) | `4d38424b99a74abb4d7649dd552e792f87781a4f2feecdd731a3b4be8ebe41fb` |
| [A 指标原件](https://github.com/didilili/ai-agents-from-zero/blob/fe3981812b959f4b0d17b04accff140ba39ed261/%E6%A1%88%E4%BE%8B%E4%B8%8E%E6%BA%90%E7%A0%81-4-%E5%BE%AE%E8%B0%83/results/batch-comparison/batch2-acc16/model/all_results.json) | `98fd5a162ca5793dc4faf06b408525c98b48a54fa163f8a47e3d1892cf277340` |
| [B 指标原件](https://github.com/didilili/ai-agents-from-zero/blob/fe3981812b959f4b0d17b04accff140ba39ed261/%E6%A1%88%E4%BE%8B%E4%B8%8E%E6%BA%90%E7%A0%81-4-%E5%BE%AE%E8%B0%83/results/batch-comparison/batch4-acc8/model/all_results.json) | `7bcc04f1249ca88b8edd52c4f1763148e6a544d97e5ae93fef4dffc1c25273e7` |
| [作者汇总](https://github.com/didilili/ai-agents-from-zero/blob/fe3981812b959f4b0d17b04accff140ba39ed261/%E6%A1%88%E4%BE%8B%E4%B8%8E%E6%BA%90%E7%A0%81-4-%E5%BE%AE%E8%B0%83/results/batch-comparison/comparison.json) | `f708fa1b2ac88f2de4cccb4f77f7b4405f868f7ad331c42de5c68f311f91bd5c` |

- `input/{batch2-acc16,batch4-acc8}/config.yaml` 保留原有字段名和值，去除目录字段 dataset_dir 与 output_dir。per_device_train_batch_size 和 gradient_accumulation_steps 是配置的微批与累积数。
- 两组 `input/<运行名>/all_results.json` 分别原样取自上游同名运行的 model/all_results.json。epoch、train_loss、eval_loss、train_runtime 是运行级指标。上游记录的目录结构与指标采集器由作者维护。
- `input/comparison.json` 选取上游同名文件的环境、数据指纹、有效批量、更新次数和具名运行状态字段，字段名和值保持原义。update_steps 是作者的实验汇总，缺少逐个成功更新、每卡或采样器事件。data_sha256 也是作者提供的摘要，本项目未读取训练或验证数据来重算它们。
- `input/log-excerpts.csv` 从两份真实 train.log 末尾训练和评估指标段摘出数字。run 取自源目录，section 取自指标段，metric 和 printed_value 保留打印的字段名和精度。可用下表字节范围在固定源文件复查。日志打印值已与高精度 all_results.json 按显示精度核对。

| 上游日志 | 完整文件 Git blob SHA-1 | 读取的字节区间（含两端，零基） | 该区间的 SHA-256 |
| --- | --- | --- | --- |
| [A train.log](https://github.com/didilili/ai-agents-from-zero/blob/fe3981812b959f4b0d17b04accff140ba39ed261/%E6%A1%88%E4%BE%8B%E4%B8%8E%E6%BA%90%E7%A0%81-4-%E5%BE%AE%E8%B0%83/results/batch-comparison/batch2-acc16/train.log) | `b8dcb8172d899cc6f7ccc538dd77278be8ec8a49` | 24724–37011 | `cce425fd4c3351b13a8c9504b163e748ef4c6c2bf249aab00995cd5731d3c24f` |
| [B train.log](https://github.com/didilili/ai-agents-from-zero/blob/fe3981812b959f4b0d17b04accff140ba39ed261/%E6%A1%88%E4%BE%8B%E4%B8%8E%E6%BA%90%E7%A0%81-4-%E5%BE%AE%E8%B0%83/results/batch-comparison/batch4-acc8/train.log) | `5743cf6bae0e5765875d4cac0c856ca9653b5d75` | 25024–37311 | `c11ebd5b4c12f64c803c493686569d0e72661c6bb71edb8bbf1d3271ad228c15` |

## 来源与转载许可

上游仓库根许可为 MIT，版权声明为 Copyright (c) 2026 didilili。固定版本的案例目录内未发现另列的许可。随本例再分发作者仓库中的两份指标、小型配置与日志字段节选，并原样保留上游许可全文。此处的许可说明仅针对这些作者材料；模型、训练语料、生成样本和第三方软件另有各自条款，本例未收录它们。[上游许可](https://github.com/didilili/ai-agents-from-zero/blob/fe3981812b959f4b0d17b04accff140ba39ed261/LICENSE) · [随附许可](UPSTREAM-LICENSE.txt)
