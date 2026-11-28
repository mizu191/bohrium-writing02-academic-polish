# 限定强度守恒与语义保持规则（hedging-rules）

润色最容易“改坏”的地方是悄悄改变结论强度。本规则用于分句诊断与独立语义复核。

## 一、限定强度阶梯（不得跨级替换）

由弱到强：

```
suggest / may / might / could / possibly / appear / indicate
  < support / is consistent with
  < show / find / reveal
  < demonstrate / establish / confirm / prove / verify
```

规则：**替换动词时只能在“语义等价”的格内替换**（如 `demonstrate` → `show` 需谨慎，可能偏弱；`suggest` → `demonstrate` 是错误升级）。若原文已用强动词且数据确实支持，保留；不确定时保留原文，不进入修改日志，并将该 ID 写入 `author_queries`。

## 二、因果 vs 相关（不得互换）

- `correlates with / associated with / related to` ≠ `causes / leads to / results in / is responsible for`
- 中文“与…相关”≠“导致/造成/引起”。
- 改文若把相关性写成因果性，必须回退。

## 三、否定范围

- `not all / not every` ≠ `none`
- `did not show a significant difference` ≠ `showed no difference`
- `cannot be excluded`（不能排除）≠ `is excluded`（已排除）
- 中文“不都/未必/并不一定”保持其范围，不写成“都不/一定”。

## 四、条件与量词

- `if A, then B` ≠ `B holds only if A`；`sufficient` ≠ `necessary`
- `most / many / some / few` 层级不得互换
- `may be due to` 保留“可能”，不删

## 五、过度同义替换禁止

以下替换会偏移专业含义，除非术语表明确允许，否则保留原文：

- `validate` ≠ `verify`；`estimate` ≠ `calculate`；`assume` ≠ `prove`
- `methodology` ≠ `method`；`algorithm` ≠ `model`；`parameter` ≠ `variable`
- `significant`（统计显著）≠ `important`（重要）

## 六、自检清单（每句改后必查）

1. 这句话的结论比原文强了还是弱了？若变了，回退。
2. 数字、单位、显著性水平（`p < 0.05` 等）原样？
3. 引用编号、图/表指向原样？
4. 因果/相关、否定范围、条件、量词是否与原句一致？
5. 有没有新增原文没有的事实或断言？
