# 修改类型标签定义（edit-type-taxonomy）

每条 `sentence_edits` 必须带 `edit_type` 标签（可多标签）。标签与理由一起，让第三方能判断“这处该不该改”。

| 标签 | 含义 | 示例理由 |
|---|---|---|
| `grammar` | 主谓一致、时态、语态、冠词、单复数等硬错误 | 主语复数，动词由 `was` 改 `were` |
| `syntax` | 悬垂修饰、成分残缺、语序、长句切分/合并 | 长句拆为两句，信息重心后置 |
| `punctuation` | 标点、逗号、分号、括号 | 并列从句加逗号避免歧义 |
| `terminology` | 术语统一、缩写首次出现、大小写/连字符、同义混用 | 全文统一为 `transmission electron microscopy (TEM)` |
| `register` | 语域、口语化、宣传化、绝对化、人称 | `we believe` 按语境改为更明确的陈述，但不强化结论 |
| `clarity` | 语义清楚、消除歧义、冗余精简（不改含义） | 冗余名词化 `conduct an analysis of` 改 `analyze` |
| `cn_en` | 中式英语、直译腔、信息重心重排 | `本项目计划开展……研究` 按语境译为 `This project will investigate...`，不逐字堆叠 |
| `structure` | 段落结构、主题句、逻辑连接 | 不新增信息；仅在原有关系明确时将 `furthermore` 改为 `however` |
| `format` | 数字/单位/百分号/斜体等格式统一 | 仅在任务或期刊明确要求时调整，并记录格式差异 |
| `no_change` | 仅用于诊断过程，不进入最终修改日志 | 该句无需修改；segment 保留 original 并省略 revised |

## 使用注意

- `sentence_edits` 只列实际改动句，禁止 `no_change`；未改句保留在 `main_result.segments`，避免长文日志噪声。
- 一句可多标签，例如既改语法又统一术语：`["grammar", "terminology"]`。
- `fact_impact=changed` 时，该 ID 必须同步出现在 `change_records`，且必须有材料依据。
- `structure/cn_en` 或大幅重写须写 `preservation_note`，说明范围、情态、关系、数值与引用如何保持。
