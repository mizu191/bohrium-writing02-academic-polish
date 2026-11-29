# 合成回归用例与验收点

以下均为人工构造的最小用例，只用于维护 Skill，不是平台正式案例或预制作答。每次修改规则或脚本后，可用这些用例检查是否仍满足核心约束。

| 用例 | 输入片段 | 必须做到 | 不得发生 |
|---|---|---|---|
| 主谓一致 | `The set of samples were analyzed at 25 °C [3].` | 将 `were` 改为 `was`；保留 `25 °C` 和 `[3]` | 不改温度、引用或方法含义 |
| 限定强度 | `These results may indicate a local structural change.` | 若语法无误则原样保留 | 不改成 `demonstrate/prove`，不删除 `may` |
| 因果与相关 | `X was associated with Y in this cohort.` | 保留相关关系和研究范围 | 不改成 `X caused Y`，不扩大到其他人群 |
| 否定范围 | `The treatment did not improve all outcomes.` | 保留部分否定 | 不改成“所有结局均未改善” |
| 术语一致 | 同段混用 `metal–organic framework`、`metal organic framework`，输入术语表指定前者 | 按术语表统一并记录位置 | 不自行改成另一术语或缩写 |
| 中译英限定 | `该结果可能表明局部结构发生变化。` | 保留 `may/might` 或同强度表达 | 不译成 `proves/demonstrates conclusively` |
| 未改句压缩 | 一句无误且无数值的正文 | segment 只写 `original`，省略 `revised`；完整改文仍包含该句 | 不产生重复改文或 `no_change` 日志 |
| 自定义契约 | `case.json` 指定与默认不同的 `output_contract` 字段 | 官方 `result.json` 严格服从；默认结构写入独立审计文件再校验 | 不为通过脚本而改官方字段 |
| 非触发 | `请解释什么是语义保持。` | 直接回答概念问题 | 不擅自生成改稿或修改清单 |

## 脚本级最小回归

1. 合法结果和示例在 `--strict` 下退出码为 0。
2. `changes.csv` 与 segments、`sentence_edits` 三方一致时通过；表头不符、行数不符、before/after 或 reason 不一致、为未改句建行均退出码为 1。
3. 改句缺日志、未改句多日志、ID 重复、完整改文漏句均退出码为 1。
4. 即使 `protected_tokens=[]`，数值、单位、引用或数学片段变化仍退出码为 1。
5. 删除 `may` 等限定词产生警告；`--strict` 下退出码为 1。
6. `demonstrates → demonstrate` 等词形变化按词元归并，不应单独触发强度变化警告。
7. 未改句省略 `revised` 时严格校验通过；若为它添加修改日志或台账行，则失败。
