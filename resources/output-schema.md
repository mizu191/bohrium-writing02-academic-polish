# result.json 输出契约（默认字段详解）

若 `/input/case.json` 或 `/input/task.md` 定义了 `output_contract`，以输入字段名为准；否则使用本结构。即使字段名不同，也不得缩减目标产物、覆盖台账、逐句修改、事实来源、QA、版本边界和不确定性。

## 顶层字段

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `case_id` | string | 是 | 案例标识，取自 case.json 或输入文件名 |
| `status` | string | 是 | `success / partial / failed`，如实填写 |
| `summary` | string | 推荐 | 2–4 句：做了什么、覆盖范围、主要限制 |
| `input` | object | 是 | 输入标识、范围和解析结果 |
| `target_deliverable` | object | 是 | 目标产物；含完整改文与可编辑路径 |
| `main_result` | object | 是 | 全部覆盖 segments、实际改句日志与术语变化 |
| `fact_source_mapping` | array | 是 | 数字、术语、引用、图表与论断的来源/修改记录 |
| `author_queries` | array | 是 | 无法判断、语义不明或术语冲突，含相关 segment_id |
| `qa` | object | 是 | 七类检查的实际状态与证据 |
| `version_boundary` | object | 是 | 差异、人工确认、材料缺口和异常 |
| `uncertainty` | array | 是 | 不确定性与假设 |
| `change_records` | array | 是 | 授权事实修正、回退及其他重要改动记录 |

## `input`

```json
{
  "source": "原文路径或标识",
  "scope": "abstract",
  "genre": "journal_paper",
  "language_direction": "zh2en",
  "audience": "材料科学同行",
  "format": "markdown",
  "edit_level": "light",
  "spelling_convention": "unknown",
  "style_guide": "unknown"
}
```

缺失字段写 `unknown`，不得臆测。`genre` 可取 `journal_paper | thesis | grant_proposal | review_response | abstract | unknown`；`language_direction` 可取 `zh2en | en2en | en2zh | zh2zh | mixed | unknown`。

## `target_deliverable`

```json
{
  "revised_text": "完整润色后文本，必须直接嵌入，不得只给路径",
  "revised_text_path": "/app/output/polished.md",
  "format": "markdown"
}
```

`revised_text` 与可编辑文件内容一致；全部非省略 segment 的改文应按原顺序出现在其中。

## `main_result.segments`：完整覆盖与逐句保护台账

范围内每个源句或非正文块恰好一条：

```json
{
  "segment_id": "P0001-S01",
  "original": "The nanoparticles has a size of 12.4 nm [12].",
  "revised": "The nanoparticles have a size of 12.4 nm [12].",
  "protected_tokens": ["12.4 nm", "[12]"],
  "preservation": {
    "claim_strength": "unchanged",
    "scope": "unchanged",
    "polarity": "unchanged",
    "causality": "not_applicable",
    "comparison": "not_applicable",
    "agency": "unchanged"
  }
}
```

- ID：正文句 `P0001-S01`，标题/表格行/公式/代码块 `P0001-B01`；保持原顺序、全篇唯一。
- `original`：非空源文。改句填写 `revised`；**未改句省略 `revised`，表示与原文完全相同**，避免重复保存。只有任务明确授权省略时才可显式写 `revised=""`，并加 `"omission_authorized": true`。
- `protected_tokens`：字面字符串数组；每个 token 在原/改文中的出现次数必须相同。
- `preservation`：改句必填；六项取值 `unchanged | not_applicable | unclear`。任一 `unclear` 必须在 `author_queries` 中出现该 ID。
- 未改句保留 `original`、省略 `revised`，不进入修改日志；完整改文仍必须包含该句。

## `main_result.sentence_edits`：仅实际改动句

```json
{
  "segment_id": "P0001-S01",
  "edit_type": ["grammar"],
  "reason": "主语 nanoparticles 为复数，将 has 改为 have。",
  "fact_impact": "none",
  "preservation_note": "数值、单位和引用原样保留；论断范围与强度未变。"
}
```

- 原/改文由对应 segment 提供，不在日志中重复；`edits.md` 并排展示二者，且必须与 segment 完全一致。
- `edit_type` 为 `resources/edit-type-taxonomy.md` 中非 `no_change` 标签的非空数组。
- `fact_impact`：`none | check | changed`；`changed` 必须在 `change_records` 中记录同一 ID 及依据。
- `structure/cn_en` 重排或文字差异较大时，`preservation_note` 必填，具体说明范围、情态、关系、数值和引用如何保持。
- `main_result.sentence_edit_count == sentence_edits.length`；改句集合与日志 ID 集合必须完全相同。

另有：

- `changes_path`：`changes.csv` 台账路径。
- `terminology_table_path`：术语表路径。
- `terminology_changes`：`{concept, before, after, reason}` 数组。

## `main_result.changes_path`：逐处修改台账（机器核对）

`changes.csv` 表头固定为 `segment_id,edit_type,original,revised,reason,fact_impact,preservation_note`；每行对应一个实际改句。`edit_type` 多项用 `;` 连接；`original/revised` 与对应 segment 完全一致；`reason/fact_impact/preservation_note` 与对应 `sentence_edits` 完全一致；行数等于 `sentence_edit_count`。字段内含逗号、引号或换行时按 CSV 标准转义，不另造列。

```csv
segment_id,edit_type,original,revised,reason,fact_impact,preservation_note
P0001-S01,grammar,"The nanoparticles has a size of 12.4 nm [12].","The nanoparticles have a size of 12.4 nm [12].","主语 nanoparticles 为复数，将 has 改为 have。",none,数值、单位和引用原样保留
```

## `fact_source_mapping`

每条 `{item_type, original, kept, source, note}`：

- `item_type`：`number | term | citation | figure | table | equation | claim`。
- `source`：原文位置或 segment_id。
- `kept=true` 表示原样保留；`kept=false` 必须在 note 和 `change_records` 说明依据。不新增材料外事实。

## `author_queries`

推荐每条 `{segment_id, query, reason}`。语义不明、术语冲突、无法判断或 `preservation=unclear` 均在此列出；不要以确定语气掩盖。

## `qa`

七项均为 `{status, evidence}`，`status` 取 `pass | warn | fail | not_applicable`：

```json
{
  "coverage": {"status": "pass", "evidence": "segments 覆盖 P0001-S01 至 P0001-S03"},
  "terminology": {"status": "pass", "evidence": "/app/output/terminology.md"},
  "numbers_units": {"status": "pass", "evidence": "protected_tokens 计数一致"},
  "citations_figures": {"status": "pass", "evidence": "引用 [12] 与 Fig. 3b 原样"},
  "modality_scope": {"status": "pass", "evidence": "情态、范围、极性逐项回读"},
  "semantic_review": {"status": "pass", "evidence": "原文—改文独立并排复核"},
  "mechanical_validation": {"status": "pass", "evidence": "/app/output/validation.json"}
}
```

状态必须反映实际执行；未执行不得写 `pass`。

## `version_boundary`

```json
{
  "diff_path": "/app/output/edits.md",
  "manual_confirmation": ["需要人工确认的条目"],
  "material_gaps": ["材料缺口"],
  "exceptions": ["异常"],
  "unconfirmed_parts": ["未确认部分"],
  "completed_segment_ids": ["P0001-S01"],
  "remaining_segment_ids": []
}
```

部分完成必须 `status="partial"`，并用 completed/remaining ID 明确边界；材料缺失、无法判断、运行失败分别说明。

## 校验

```bash
python "<loaded-skill-dir>/scripts/validate_polish.py" /app/output/result.json --report /app/output/validation.json
```

0 通过，1 校验失败，2 输入/用法错误。脚本自动比对数值、带单位数值、引用、交叉引用与数学片段，对限定强度、否定、因果和量词变化给出语义风险警告，并将 `changes.csv` 与 segments、`sentence_edits` 做三方核对；它不能代替独立语义回读。

若官方 `output_contract` 与默认结构不同，`result.json` 严格服从官方字段；将默认结构的审计对象写入 `/app/work/edit-audit.json`，对该文件运行脚本，报告仍写 `/app/output/validation.json`。
