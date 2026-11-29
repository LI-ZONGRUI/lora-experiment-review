# 亲手实现第一个 Python 工具

先做 `compare_config`。它只有两份已解析的配置作为输入，一条字段对比就能说明一次实验改了什么。三个入口都是 Python 函数，当前调用均抛出 `NotImplementedError`。Skill 本身仍可只读评审原始材料。

## 第一个小任务

1. 读 [配置向量](../tests/vectors/config.json)。先手写 `lora.r`、`model.revision`、`optimizer.lr`、`seed` 四行的预期判断，再对照文件里的 `expected`。
2. 在项目根目录运行 `python3 -m unittest tests.test_contract_config -v`，看到三个待实现错误。在 [compare_config.py](../tools/compare_config.py) 中完成自己的实现，再跑同一条命令。验收条件是三个业务测试都为 `ok`。
3. 给自己加一道新题：当两边都没有同一项的实测值时，应如何报告？先增加输入与预期，观察测试，然后改实现。保留已有向量作为回归基线。

### 配置函数的边界

`compare_config(a, b) -> dict`。每侧为 `{"src":"config.json#resolved","values":{"lora.r":4}}` 形式的对象。src 是非空来源定位，values 已按同一单位和语义整理为扁平字段表，键是非空字段名，值限 JSON 标量（字符串、布尔值、有限数或 null）。只比较传入的配置证据；是否实际加载、列表顺序如何解释，由上游对照原始材料核对。

输出配置接口版本 `"0.3"`、status、按 Unicode 码点排序的字段并集、两侧来源，完整形状见配置向量。各行记录 key、a、b、match。任一方缺字段或 null 时，对应值写 null，match 为 `unverified`。其余按同类型同值判断 `equal` 或 `different`；数值可跨整数与小数比较，布尔值单列。输入形状或值域不合法时，按 A 后 B 返回首个 `{"schema_version":"0.3","status":"error","code":"invalid_field","run":"B"}` 形式的对象，不附部分结果。

## 接下来的两项

两个函数都接收可逐行迭代的 UTF-8 已解码 JSONL 文本（例如已打开的文本文件）。输入版本为既有的 `"0.2"`。从两侧 `run` 和相应明细开始动手；完整契约的必需键、空值、校验和错误行号按[工具契约](../skills/lora-experiment-review/references/tools-contract.md)执行。输入含完整三类记录；先验证文件，再输出本模块所属字段。两项都返回 dict。

|函数|成功结果的内容|先手算再动手|
|---|---|---|
|[`audit_tokens(lines)`](../tools/audit_tokens.py)|schema_version、status、steps、token_total、stepwise、loss_micro、run_src|先逐更新配对，再算 B−A。冻结向量的总量同为 4，步差为 +1、−1，loss 微平均 1.75→1。另验缺步、零分母、布尔值冒充计数、同位置换标签。|
|[`compare_eval(lines)`](../tools/compare_eval.py)|schema_version、status、items、coverage、paired_points、paired_max、paired_micro、report_scope、run_src|先核对 ID 和规则，再算共同题集。例中题分 4/4→3/4。缺一题时报告子集；规则变化时不能给共同得分差。|

错误结果仅含 schema_version、status=`error`、code、line。首错顺序、重复键、范围、分母以及可选位置坐标的语义见原契约。整组虚构[输入](../tests/vectors/run-pair.jsonl)和[手算期望](../tests/vectors/run-pair.expected.json)随版本冻结。修改规范时显式审阅期望，测试期间不从待测函数更新答案。

## 运行与判断

下列命令在项目根目录运行，只用 Python 3 标准库。

```sh
python3 -m unittest discover -s tests -p 'test_scaffold.py' -v
python3 -m unittest discover -s tests -p 'test_contract*.py' -v
```

第一条只检查函数签名及夹具能否读入。第二条执行三个入口并断言业务结果。本版第一条应成功，第二条应因未实现而返回非零。开发时也可按模块运行 `python3 -m unittest tests.test_contract_tokens -v` 或 `python3 -m unittest tests.test_contract_eval -v`。同一批业务断言将直接检验后续实现；测试代码没有使用 skip 或 expectedFailure 把未实现计作通过。
