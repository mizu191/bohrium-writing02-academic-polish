# 学术语言润色 Skill — 使用与方法说明

版本：6.0（v4 精简基线 + 确定性输入预备 + 漂移回退 / 可选 summary）
适用：Agent 调用；全部资源为 UTF-8 文本；校验脚本仅依赖 Python 3 标准库，无第三方依赖或手工步骤。

## 1. 用途与边界

对已有学术底稿做**分句级最小编辑**：修正语法/句法、统一术语、贴合目标语域、保持语义与事实来源，交付完整改文、逐句修改理由、术语表、来源映射、版本边界和真实校验报告。

适用文体：期刊论文、学位论文、基金申请书、审稿回复、英文摘要。适用方向：中译英、英文润色、英译中、中文润色、中英混排。

- **触发**：用户要求润色/改写/校对/修改/翻译已有学术底稿。
- **不触发**：纯内容问答、从零写作、文献综述、数据或图表复现。

## 2. 调用步骤

1. 读 `/input/case.json` 与 `/input/task.md`（若存在），取 `case_id`、任务、原文路径、范围、文体、格式、术语表、风格规则和 `output_contract`。
2. 读实际原文与事实底稿；PDF 用 `pdftotext` 或已有解析文本，不根据文件名臆测内容。
3. 优先运行 `scripts/prepare_polish.py`，生成稳定层级 ID、输入快照和逐句 `protected_tokens` 台账；复杂输入或自动识别失败时人工分句并记录异常。
4. 建立术语表，逐句诊断并做最小充分编辑；未改句不进入修改日志。
5. 重组全文，执行覆盖、一致性和独立语义复核。
6. 运行校验脚本，修正所有 error，再写最终产物。

## 3. 输出

写 `/app/output/`：`result.json`、`polished.md`、`edits.md`、`terminology.md`、`facts.md`、`boundary.md`、`validation.json`；Office/图表另附真实 PDF/PNG 预览。

`result.json` 建议带一句 `summary` 概述范围与限制；`target_deliverable.revised_text` 直接包含完整改文；`main_result.segments` 证明全部源句覆盖；未改句省略 `revised` 以避免重复；`sentence_edits` 只记录实际改句。默认字段见 `resources/output-schema.md`；若输入提供 `output_contract`，以输入为准。

## 4. 关键方法

- **最小编辑**：按 `resources/editing-checklist.md` 先诊断硬错误，再处理术语、语域和清晰度；被动语态、第一人称或长句本身不视为错误。
- **确定性输入预备**：`prepare_polish.py` 自动分句、分配稳定 ID、提取数值/引用/公式保护 token，减少手工编号和重复输出；科学专名仍须人工补充。
- **稳定 ID 与保护台账**：每个源 ID 恰好一次；数字、单位、引用、图表/公式/章节指向等字面 token 出现次数不变。
- **语义保持**：逐项核对论断强度、范围、极性、因果、比较和行为主体；保留限制、阴性结果和不利细节。
- **术语表驱动回扫**：同一概念全篇一种写法，缩写首次出现为“全称（缩写）”。
- **双向日志审计**：每条日志通过 ID 对应实际改句，每个改句都有日志；原/改文在 segments 与 edits.md 中核对，不重复存储。
- **改写与审校双通道**：编辑后独立回读；中译英另做回译校验。
- **机械预检与语义风险报警**：自动抽取数值、单位、引用、交叉引用和数学片段进行比对，并标记限定词、否定、因果词和量词变化；脚本不能替代科学语义判断。
- **漂移即回退**：自动保护或限定强度被判定漂移时，默认回退原文，不换措辞再改；确需改动必须有材料依据并进入 `change_records`。

## 5. 校验

从已加载的 Skill 目录解析脚本路径：

```bash
python "<loaded-skill-dir>/scripts/validate_polish.py" /app/output/result.json --report /app/output/validation.json
```

退出码：0 通过，1 校验失败，2 输入/用法错误。本地回归覆盖：合法 fixture 与示例严格通过；未改句省略 revised 严格通过；漏改句日志失败；漏填 protected_tokens 时数值/单位篡改仍失败；删除限定词默认报警、严格模式失败。输入预备已验证中英文混合分句、小数/缩写边界、温度/引用/图表保护 token，以及多原文候选时退出码 2。正式评分结果不由本说明预先声称。

## 6. 限制与失败处理

不补数据、不改结论方向、不新增文献。材料不足、术语冲突、上下文不全或文体不明时明确标注；异常分支见 `SKILL.md`。部分完成须给出 completed/remaining segment ID，失败须写 exceptions。

## 7. 资源清单

- `SKILL.md`：主流程与决策规则
- `resources/editing-checklist.md`：硬错误诊断、最小编辑与反例
- `resources/output-schema.md`：result.json 字段详解
- `resources/style-guide.md`：五种文体语域规则
- `resources/hedging-rules.md`：限定强度与语义保持
- `resources/cn-en-rules.md`：中式英语、直译腔、名词化与回译
- `resources/terminology-template.md`：术语表格式与统一
- `resources/edit-type-taxonomy.md`：修改类型标签
- `scripts/prepare_polish.py`：确定性分句、稳定 ID 与保护 token 预备
- `scripts/validate_polish.py`：可执行机械预检
- `examples/example-inout.md`：最小调用示例（示意，非正式答案）
- `examples/regression-cases.md`：合成回归用例与验收点

## 8. 维护与复用

术语表、风格规则、修改标签和校验脚本可直接用于其他稿件与学科。新增学科术语时扩充术语表，无需改变主流程；修改输出字段时同步更新 `output-schema.md`、示例和校验脚本。
