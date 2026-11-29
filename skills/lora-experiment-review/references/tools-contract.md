# 后续 Python 工具的输入输出约定（0.2）

供未来实现和离线测试。本版 Skill 可以直接读原始材料；下面的 JSONL 只约定确定性对齐与算术。模型是否同源、样本是否污染、哪个改动导致结果，仍由评审根据原证据判断。

## 输入

UTF-8 JSONL，每个非空行一个对象。每行均须含 `schema_version:"0.2"`、`run:"A"|"B"`、`kind`、`src`（非空字符串，原文件和行号、JSON 路径或表行）。下表列出的键均须给出；带 `?` 的值可为 JSON `null`，表示缺证据。未知扩展键忽略，缺必需键、类型/域错误、非有限数、同一对象重复键均报错。数值禁止字符串或布尔值。ID 是非空区分大小写的字符串，保留前导零。数值比较按原十进制数，运算不使用展示层舍入值。

|kind|每行另含的键和类型|语义与主键|
|---|---|---|
|`run`|`step_range`: [正整数,正整数]?；`expected_items`: 唯一 ID 数组?；`eval_set`, `rubric`, `protocol`, `loss_basis`: 各为非空字符串?|每运行恰一行。闭区间记录此次比较的实际连续更新范围（起≤止）。题目清单含所有计划评测项及试次，未知用 null。后三种标识须对应同版本评分规则、生成/评测条件和 loss 口径（含阶段、目标、归约与分母单位）。标识相等的语义由导出者根据证据确认。|
|`step`|`optimizer_step`: 正整数；`sample_ids`: ID 数组?；`supervised_tokens`: 非负整数?；`loss_sum`、`loss_denominator`: 有限数?|键为 (run, optimizer_step)。每行一个**实际更新**，全数据并行组/全部累积微批已合并；不再乘卡数或累积步数。ID 保留消费次序和重复，可另用带片段标识的 ID。计数须按最终 loss 目标核实，局部计数或纯输入 token 留 null。loss 两数同给或同 null；分母≥0，分母为 0 时分子须为 0。|
|`item`|`item_id`: ID；`item_key`: 非空字符串?；`score`: 有限数?；`max_points`: 正有限数?|键为 (run, item_id)。若有多试次，把稳定试次号编入 ID 后再配对。`item_key` 标识相同题面和参考答案，可用版本化记录或同规则摘要。仅承载越高越好的逐题可加点数，且 0≤score≤已知满分。其余指标按原口径另报。|

跨行同主键即 `duplicate_key`，包括内容完全相同时；先在导出端辨认续训/重复写日志的来源。已知区间或题单之外的行报 `out_of_scope`。仅有本地微批时，先按真实更新边界和数据并行分片去除重复副本，核实是否覆盖每个微批与 rank，再归一化；缺失部分用 null。实际缺步、缺题保留缺口。细节与原字段映射见 [输入指南](inputs.md)。

### 虚构的完整测试输入

```jsonl
{"schema_version":"0.2","kind":"run","run":"A","src":"a.md#表头","step_range":[1,2],"expected_items":["e1","e2"],"eval_set":"tiles@1","rubric":"points@1","protocol":"greedy@1","loss_basis":"train-nll/unweighted-token"}
{"schema_version":"0.2","kind":"run","run":"B","src":"b.md#表头","step_range":[1,2],"expected_items":["e1","e2"],"eval_set":"tiles@1","rubric":"points@1","protocol":"greedy@1","loss_basis":"train-nll/unweighted-token"}
{"schema_version":"0.2","kind":"step","run":"A","src":"a.md#s1","optimizer_step":1,"sample_ids":["t1"],"supervised_tokens":1,"loss_sum":4,"loss_denominator":1}
{"schema_version":"0.2","kind":"step","run":"A","src":"a.md#s2","optimizer_step":2,"sample_ids":["t2"],"supervised_tokens":3,"loss_sum":3,"loss_denominator":3}
{"schema_version":"0.2","kind":"step","run":"B","src":"b.md#s1","optimizer_step":1,"sample_ids":["t1"],"supervised_tokens":2,"loss_sum":2,"loss_denominator":2}
{"schema_version":"0.2","kind":"step","run":"B","src":"b.md#s2","optimizer_step":2,"sample_ids":["t2"],"supervised_tokens":2,"loss_sum":2,"loss_denominator":2}
{"schema_version":"0.2","kind":"item","run":"A","src":"a.md#e1","item_id":"e1","item_key":"tile-green@1","score":1,"max_points":1}
{"schema_version":"0.2","kind":"item","run":"A","src":"a.md#e2","item_id":"e2","item_key":"tile-red@1","score":3,"max_points":3}
{"schema_version":"0.2","kind":"item","run":"B","src":"b.md#e1","item_id":"e1","item_key":"tile-green@1","score":1,"max_points":1}
{"schema_version":"0.2","kind":"item","run":"B","src":"b.md#e2","item_id":"e2","item_key":"tile-red@1","score":2,"max_points":3}
```

## 输出

成功返回一个 JSON 对象。下例给出上面向量的**完整预期输出**与字段嵌套。任何 A/B 数对均按该顺序，三元数组为 [A, B, B−A]，缺值及其依赖的差值为 null。排序与聚合规则如下。

```json
{
  "schema_version":"0.2","status":"ok",
  "steps":[
    {"id":1,"tokens":[1,2,1],"sample_ids":[["t1"],["t1"]],"src":["a.md#s1","b.md#s1"]},
    {"id":2,"tokens":[3,2,-1],"sample_ids":[["t2"],["t2"]],"src":["a.md#s2","b.md#s2"]}
  ],
  "token_total":[4,4,0],"stepwise":"different",
  "loss_micro":[1.75,1,-0.75],
  "items":[
    {"id":"e1","score":[1,1,0],"max_points":[1,1],"match":"paired","src":["a.md#e1","b.md#e1"]},
    {"id":"e2","score":[3,2,-1],"max_points":[3,3],"match":"paired","src":["a.md#e2","b.md#e2"]}
  ],
  "coverage":{"paired":2,"expected":[2,2],"observed":[2,2]},
  "paired_points":[4,3,-1],"paired_max":4,"paired_micro":[1,0.75,-0.25],
  "report_scope":"full","run_src":["a.md#表头","b.md#表头"]
}
```

- `steps` 取两侧已知区间与已观察步号的并集，按步号升序。某侧缺行则对应值和 src 均为 null。`token_total` 各侧须已知完整区间且每步有计数才求和；范围起止不同则其总量差值留 null。`stepwise` 有任一已对齐步计数不同或已知范围不同时为 `different`；否则仅在范围相同且逐步齐全时为 `equal`，其余为 `unverified`。
- `loss_micro` 的每侧须有明确 loss 定义、完整同一观察区间内所有不重叠步的可加分子/分母，按 Σloss_sum / Σloss_denominator。总分母为 0 或资料缺失则 null。比较差值还要求两侧的 `loss_basis` 和区间相同。与实际训练器展示的「每步平均再平均」分开标记。[PyTorch CrossEntropyLoss](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html) · [Transformers 归约说明](https://huggingface.co/docs/transformers/grad_accumulation)
- `items` 取题单与已观察题的并集，按 ID 的 Unicode 码点序。逐题 `match` 依次取首个适用值：`missing`（任一行缺失），`incompatible`（任一已知的题面/参考标识、规则、protocol 或满分明确不同），`unverified`（上述可比字段或任一得分为空），其余为 `paired`。仅 paired 计算分差。集合版本不同仍可评价通过核对的交集。
- `coverage` 分列可比配对数、期望题单大小（不明为 null）、实际记录数。`paired_points` 为配对题两侧得分之和及差；`paired_max` 是这些题共同的满分之和；`paired_micro` 用各侧总分除以共同满分，包含差值。配对为零时三元组各项均为 null，满分合计为 0。`report_scope` 仅在配对非空、题集版本已知相等、两张已知题单集合相等且全部配对时为 `full`，有配对但未满足条件为 `subset`，无配对为 `none`。
- 状态 `ok` 表示契约格式可处理，包含 null 或失配的有效结果。文件有误返回 `{"schema_version":"0.2","status":"error","code":"duplicate_key","line":11}` 形式，不同时给出部分汇总。按文件顺序报第一个错误；每行依次检查 JSON 及重复对象键（`invalid_json`）、版本（`unsupported_version`）、结构和数值域（`invalid_field`）、主键冲突（`duplicate_key`）。文件结束后检查缺 run（`missing_run`, line 为 null），再按输入顺序检查范围（`out_of_scope`）。line 从 1 起，包含空行。

### 边界向量

以下操作分别从完整输入单独开始，给出受影响的输出。只改变整数计数的测试可直接精确比较；涉及非终止小数时，测试允许 1e−9 的绝对误差。

|变动|预期|
|---|---|
|删除 A 的步 2|仍输出步 2，tokens 为 [null,2,null]；token_total 为 [null,4,null]；stepwise 仍是 different（步 1 已有实证）；loss_micro 为 [null,1,null]。|
|删除 B 的 e2|e2 标 missing；coverage 的 paired=1、expected=[2,2]、observed=[2,1]；paired_points=[1,1,0]，paired_max=1，report_scope=subset。|
|把 B 的 rubric 改为 points@2|两题均 incompatible，paired=0，paired_micro=[null,null,null]，report_scope=none。|
|在文件末尾重复 B 的 e2|返回 duplicate_key，line=11。|
|把 A 两步的 supervised_tokens、loss_sum、loss_denominator 全改为 0|token_total=[0,4,4]，loss_micro=[null,1,null]；任务得分保持原值。|

长日志的机器结果保留完整行与 src。给读者的摘要可以缩减展示，例如按绝对差从大到小列前 5 条，绝对差相同按上述 ID 顺序；缺失与不兼容另列总数和首个证据。所有计数、总分、分母与状态从完整对齐结果计算，注明展示条数与总数。

## 可选扩展：逐目标位置和标签

供未来实现。在任一 `step` 输入行可附加 `targets` 对象。旧输入和未启用扩展的输出仍按上文处理。下列键只在给出对象时必需。

|键|类型及含义|
|---|---|
|`complete`|布尔值。true 表示这一实际更新的全部累积微批与数据并行分片中，每个参与 loss 的目标位置均已记录一次。部分采样填 false。|
|`coord_basis`，`vocab`|各为非空字符串或 null。前者标识经核实的共同坐标约定（样本出现次数、分段和位置如何对应），后者标识 token ID 到词项的映射版本。无法核实时填 null。|
|`positions`|数组；每条为 `[sample_id, occurrence, target_offset, label_id]`。sample_id 是稳定非空字符串；occurrence 是该样本在约定范围内第几次实际出现（从 1 起，双方有记录可配对）；target_offset 是该次样本内被预测目标的零基位置；label_id 为损失实际使用的非负整数词表 ID，缺失填 null。只列有非零监督权重的位置，src 继承本步记录。|

在同一优化器步以三元键 `[sample_id, occurrence, target_offset]` 对齐。offset 指向目标 token，普通 causal shift 后应还原到目标在原样本的位置；packing 的物理槽、rank、微批号不能直接充当跨运行坐标。重复曝光需区分 occurrence。切分、分词或插删使坐标失去对应时，需有明确位置映射才能声明同一 coord_basis。

扩展输出在对应的 `steps[]` 行增加 `target_diff`，双方均未提供扩展时省略。它含三个数组，各自无法验证时为 null：

- `left` 和 `entered` 分别列 A 独有、B 独有的三元键，表示退出/进入**该步监督集合**。两侧均完整且 coord_basis 已知相等才求集合差。该差不能独自说明是掩码变化、换样本还是跨步移动。
- `replaced` 仅列共同键上实际 label 改变的 `[sample_id, occurrence, target_offset, A_label_id, B_label_id]`。除两侧完整、坐标可比外，还须词表标识已知相同，所有共同键的 label 已知。每个数组按样本 ID 码点序、occurrence 数值、offset 数值排序。空数组表示已核实零处，null 表示无法给出完整清单。
- 单行扩展内三元键重复报 `duplicate_key`（即使 label 相同）。若 `supervised_tokens` 已知，complete=true 时条目数必须等于它，complete=false 时不得超过它，否则报 `count_conflict`。均指向该输入行，在基础行校验通过后先查重复再查计数。未知监督数不触发计数冲突。

手算向量（两条独立 step 输入的相关字段与该步预期增量；虚构的 A、B 均报告 2 个监督 token）：

```json
{
  "A":{"complete":true,"coord_basis":"tile-pos@1","vocab":"tile-v@1","positions":[["t",1,1,40],["t",1,2,41]]},
  "B":{"complete":true,"coord_basis":"tile-pos@1","vocab":"tile-v@1","positions":[["t",1,1,42],["t",1,3,41]]},
  "target_diff":{"left":[["t",1,2]],"entered":[["t",1,3]],"replaced":[["t",1,1,40,42]]}
}
```

仅把 B 的 complete 改为 false，三项均为 null。仅把 B 共同位置的 label 改为 null，left 与 entered 仍可核实，replaced 为 null。两组 token 都为 2 的判断均不因此改变。
