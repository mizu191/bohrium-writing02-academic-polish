# 最小调用示例（示意，非正式案例结果）

> 本文件全部为**示例**，只说明接口和完整使用流程，不代表任何正式案例答案或 benchmark 结果。

## 输入示例

`/input/case.json`：

```json
{
  "case_id": "demo-001",
  "task": "润色以下英文摘要句，保留数值与引用",
  "genre": "abstract",
  "language_direction": "en2en",
  "source_text": "The nanoparticles has a size of 12.4 nm and they shows good activity [12]."
}
```

## 调用

Agent 加载本 Skill 后，读取真实输入，建立稳定 ID 与保护台账，执行最小编辑、语义复核和机械校验，再写 `/app/output/result.json`、`polished.md`、`changes.csv`、`edits.md` 等文件。

## 示意输出（`result.json`）

```json
{
  "case_id": "demo-001",
  "status": "success",
  "summary": "对示例摘要句做最小语法修正，数值、单位与引用原样保留；无术语或事实改动。",
  "input": {
    "source": "case.json/source_text",
    "scope": "abstract",
    "genre": "abstract",
    "language_direction": "en2en",
    "audience": "unknown",
    "format": "plain_text",
    "edit_level": "light",
    "spelling_convention": "unknown",
    "style_guide": "unknown"
  },
  "target_deliverable": {
    "revised_text": "The nanoparticles have a size of 12.4 nm and show good activity [12].",
    "revised_text_path": "/app/output/polished.md",
    "format": "plain_text"
  },
  "main_result": {
    "segments": [
      {
        "segment_id": "P0001-S01",
        "original": "The nanoparticles has a size of 12.4 nm and they shows good activity [12].",
        "revised": "The nanoparticles have a size of 12.4 nm and show good activity [12].",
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
    ],
    "sentence_edits": [
      {
        "segment_id": "P0001-S01",
        "edit_type": ["grammar"],
        "reason": "修正两处主谓一致；数字、单位和引用原样保留。",
        "fact_impact": "none"
      }
    ],
    "sentence_edit_count": 1,
    "changes_path": "/app/output/changes.csv",
    "terminology_table_path": "/app/output/terminology.md",
    "terminology_changes": []
  },
  "fact_source_mapping": [
    {"item_type": "number", "original": "12.4 nm", "kept": true, "source": "P0001-S01", "note": "原样保留"},
    {"item_type": "citation", "original": "[12]", "kept": true, "source": "P0001-S01", "note": "原样保留"}
  ],
  "author_queries": [],
  "qa": {
    "coverage": {"status": "pass", "evidence": "P0001-S01 恰好出现一次"},
    "terminology": {"status": "not_applicable", "evidence": "本句无术语统一动作"},
    "numbers_units": {"status": "pass", "evidence": "12.4 nm 在原/改文均出现一次"},
    "citations_figures": {"status": "pass", "evidence": "[12] 在原/改文均出现一次"},
    "modality_scope": {"status": "pass", "evidence": "无情态变化，范围与极性不变"},
    "semantic_review": {"status": "pass", "evidence": "原文与改文已并排回读"},
    "mechanical_validation": {"status": "pass", "evidence": "/app/output/validation.json"}
  },
  "version_boundary": {
    "diff_path": "/app/output/edits.md",
    "manual_confirmation": [],
    "material_gaps": [],
    "exceptions": [],
    "unconfirmed_parts": [],
    "completed_segment_ids": ["P0001-S01"],
    "remaining_segment_ids": []
  },
  "uncertainty": [],
  "change_records": []
}
```

## 示意 `changes.csv`

```csv
segment_id,edit_type,original,revised,reason,fact_impact,preservation_note
P0001-S01,grammar,"The nanoparticles has a size of 12.4 nm and they shows good activity [12].","The nanoparticles have a size of 12.4 nm and show good activity [12].","修正两处主谓一致；数字、单位和引用原样保留。",none,
```

正式运行时以真实 `/input/case.json`、`task.md` 和原始材料为准；不得把本示例当作预制作答。
