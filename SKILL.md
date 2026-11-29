---
name: academic-language-polish
description: "学术语言润色：对论文、学位论文、基金申请书、审稿回复、英文摘要做分句级最小编辑，修正语法、统一术语、贴合语域并保持事实、限定强度与来源；交付完整改文、逐句修改理由、术语表和可执行校验报告。Use when: 用户要求润色、改写、校对、修改或翻译已有学术底稿。NOT for: 纯内容问答、从零写作、文献综述、数据或图表复现。"
---

# 学术语言润色（academic-language-polish）

目标：**改得对、说得像、没改坏、讲得清**。交付“润色后完整文本＋逐句修改说明＋可复核证据”，不是写作建议或整段重写。核心原则：只改确实有问题的地方；保留作者声音、限定强度、数据、单位、引用与图表指向。

## 1. 触发判断

- **触发**：要求润色、修改、改写、校对、翻译、术语/缩写统一或语域调整，且有待改底稿。
- **不触发**：纯内容问答只回答，不擅自改写；要求从零生成全文而没有底稿时，说明缺少底稿；不做数据补造或图表复现。

## 2. 读取输入并锁定编辑边界

读实际文件，不根据文件名或领域标签臆测内容：

1. `/input/case.json`：取 `case_id`、任务、原文/材料路径、受众、文体、格式、术语表、风格规则及 `output_contract`（若有）。
2. `/input/task.md`：取必须覆盖的章节、处理项和输出要求。
3. 原文与事实底稿：PDF 用 `pdftotext` 或已有解析文本；Office 用可用解析器。检查提取是否完整。
4. 若输入定义 `output_contract` 字段名，原样服从；未定义时用本 Skill 默认结构（见 `resources/output-schema.md`），不得缩减目标产物、事实来源映射、版本边界、状态、不确定性和修改记录。

记录以下要素；缺失写 `unknown`，不得猜测：

- `genre`：`journal_paper | thesis | grant_proposal | review_response | abstract | unknown`；未指定文体时用一般学术文体并保留原文语言与作者声音，**不要默认把所有文本改成期刊论文**。
- `language_direction`：`zh2en | en2en | en2zh | zh2zh | mixed | unknown`。
- `audience`、`format`：`plain_text | markdown | latex | docx | mixed`。
- `scope`：文件、章节、段落范围；`edit_level`：`light | medium | deep`（默认 `light`）；拼写体系、期刊指南、术语表与风格规则（若给定）。

在 `/app/work` 工作，最终产物写 `/app/output`。先落盘可用草稿，再逐步完善；预算不足时保存部分结果并标 `status="partial"`。

## 3. 建立稳定 ID 与逐句保护台账

### 3.1 覆盖单位

对 UTF-8 纯文本或已提取的 Markdown/LaTeX 文本，优先用标准库脚本生成初始台账，避免手工编号和漏抄数值：

```bash
python "<loaded-skill-dir>/scripts/prepare_polish.py" --case /input/case.json --out /app/work/polish-segments.json
# 已提取到独立文本时：
python "<loaded-skill-dir>/scripts/prepare_polish.py" --source /app/work/source.txt --out /app/work/polish-segments.json
```

脚本输出 `source_sha256`、有序 segments、稳定 ID 和自动提取的 `protected_tokens`。若自动识别到多个候选原文，按真实输入用 `--field` 显式指定，不得猜测；复杂 Office/PDF 版面先提取文本，脚本失败时改为人工分句并记录异常。使用前必须检查分句边界，并补充公式变量、专名、化学式等脚本无法识别的保护项。

按原顺序为范围内全部内容建立稳定层级 ID：

- 正文句：`P0001-S01`、`P0001-S02`……（P 为原段落号，S 为段内句号）。
- 标题、表格行、公式、代码等非普通句子：`P0001-B01`……。

每个源 ID 在 `main_result.segments` 中**恰好出现一次**。不得漏句、重叠或静默删除；未改句省略 `revised`，表示 `revised == original`，不要重复保存相同文本。只有任务明确授权省略时才允许显式 `revised=""`，并设 `omission_authorized=true`。长文分批时沿用同一编号，报告完成与剩余 ID。

### 3.2 每句保护台账

每个 segment 记录 `protected_tokens`：需要从原文逐字保留且出现次数不变的字符串数组。至少覆盖实际出现的：

- 数字、正负号、小数精度、区间、单位、样本量、统计记号、时间点；
- 引用编号/引用键，图、表、公式、章节指向；
- 公式、变量、化学式、基因/蛋白/材料名、必须保留的术语或缩写。

例如 `["12.4 nm", "[12]", "Fig. 3b"]`。只放原文中确实出现的字面 token；需要改动的对象不要误列为保护 token，而应进入来源映射与修改记录。

改句还须填 `preservation`，逐项标 `unchanged | not_applicable | unclear`：

- `claim_strength`：情态与确定性；
- `scope`：研究对象、适用范围、条件、例外、量词；
- `polarity`：肯定/否定及否定范围；
- `causality`：因果与相关的区别；
- `comparison`：比较对象、方向与程度；
- `agency`：行为主体与语态所承载的主体关系。

任何 `unclear` 都必须把该 ID 写入 `author_queries`，不得宣称“已保持语义”。限定词只能在同强度近义格内调整；`suggest/may/indicate` 不得升级为 `demonstrate/prove`，反之亦然。保留限制、警示、阴性结果、不利细节、转折和指代关系。详见 `resources/hedging-rules.md`。

## 4. 分句级最小编辑

先读足够上下文，再逐句执行：

1. **诊断真实问题**：先查主谓一致、时态、冠词、代词指代、修饰关系、平行结构、比较结构和标点等硬错误，再查术语一致性、语域与清晰度；没有问题的句子原样保留。具体判据与反例见 `resources/editing-checklist.md`。
2. **最小充分编辑**：只改诊断项，保留其余措辞、语序和句式；不为“更漂亮”重写，不新增事实、重要性或确定性。被动语态、第一人称或长句本身不是错误，只有造成歧义、不符合明确风格要求或显著妨碍理解时才改；语态改动不得改变行为主体。
3. **记录改句**：在 `sentence_edits` 写 `segment_id`、`edit_type`、`reason`、`fact_impact`；原文和改文从对应 segment 引用，不在日志中重复保存。`edits.md` 必须并排展示完整原文、改文、类型和理由。标签见 `resources/edit-type-taxonomy.md`。
4. **大幅修改说明**：`structure/cn_en` 重排或文字差异较大时，另写 `preservation_note`，具体说明范围、情态、关系、数值与引用如何保持。
5. **未改句不进入修改日志**：在 segment 中保留 `original` 并省略 `revised` 即表示原样保留；不要重复写相同改文，也不要产生 `no_change` 日志。

中译英按 `resources/cn-en-rules.md` 重排主语与信息重心，并做回译校验；术语表建立与冲突处理见 `resources/terminology-template.md`。

## 5. 重组全文并做三类复核

1. **覆盖复核**：按原顺序重组全部 ID，保留标题、列表、表格、公式和引用键；确认每个源 ID 恰好一次，无重叠、遗漏或未经授权的删除。
2. **一致性回扫**：术语覆盖标题、摘要、正文、图注与结论；缩写首次出现为“全称（缩写）”；核对数字、单位、公式编号、引用及图/表/章节指向。
3. **独立语义回读**：将原文与改文并排审校，检查极性、确定性、因果、范围、条件、比较、指代及不利结果；不得新增材料外事实。

随后做**双向日志审计**：每条 `sentence_edits` 都对应一个实际改动的 segment；每个实际改动 segment 都有且只有一条日志。`edits.md` 中的原文/改文必须与对应 segment 完全一致。

## 6. 机械校验（必须实际运行）

从**本 Skill 的安装目录**解析 `scripts/validate_polish.py`，不要从当前目录猜测：

```bash
python "<loaded-skill-dir>/scripts/validate_polish.py" /app/output/result.json --report /app/output/validation.json
```

脚本使用 Python 3 标准库，检查 ID 格式与去重、改文顺序覆盖、改文—日志双向一致、必要 QA 字段及大幅修改说明；还会**自动抽取**数值、带单位数值、引用、交叉引用和数学片段进行比对，并对限定词、绝对化词、否定、因果词和量词变化报警，不依赖模型是否自觉声明。退出码：0 通过，1 校验失败，2 输入/用法错误。

若输入 `output_contract` 与默认结构不同，`result.json` 仍严格使用官方字段；另在 `/app/work/edit-audit.json` 写默认结构的完整审计对象，并对该文件运行同一脚本。不得为了让脚本通过而改动官方 result 字段。

先修正所有 error 再交付；warning 要逐项复核，确认无误时在 QA/change_records 写明依据，否则修改或列入 author_queries。**自动保护或限定强度被判定发生漂移时，默认回退为原文，而不是换一种措辞再改**；确需改动的事实或结论必须有材料依据并进入 `change_records`。将真实报告路径写入 `qa.mechanical_validation.evidence`。`status="success"` 仅在全部范围内 ID 完成、主产物齐备且校验退出码为 0 时使用；否则如实标 `partial` 或 `failed`。**脚本通过不等于语义正确**，仍须完成第 5 步语义回读。

## 7. 输出

写入 `/app/output`：

1. `result.json`：`case_id`、完整结构化结果及 QA。
2. `polished.md`（或输入对应格式）：完整可编辑改文。
3. `edits.md`：逐句修改说明（原文/改文/类型/理由/保持说明）。
4. `terminology.md`、`facts.md`、`boundary.md`。
5. `validation.json`：脚本真实输出。
6. Office/幻灯片/图表产物须另附真实渲染 PDF/PNG 预览。

默认 `result.json` 必须包含：

- `summary`（可选）：2–4 句概述做了什么、覆盖范围与限制。
- `target_deliverable.revised_text`：**完整改文本身**，不只给路径；另有 `revised_text_path` 与 `format`。
- `main_result.segments`：全部源 ID、原文和保护 token；改句另含 `revised`，未改句省略该字段。
- `main_result.sentence_edits`：仅实际改动句。
- `fact_source_mapping`、`author_queries`、`version_boundary`、`uncertainty`、`change_records`。
- `qa`：`coverage`、`terminology`、`numbers_units`、`citations_figures`、`modality_scope`、`semantic_review`、`mechanical_validation`，各含实际 `status` 与 `evidence`。

完整字段与示例见 `resources/output-schema.md`。

## 8. 异常处理

| 情形 | 处置 |
|---|---|
| 超长输入 | 稳定 ID 分批，携带术语表与保护台账；报告完成/剩余 ID，避免重叠漏段 |
| 编码/OCR 损坏 | 保留原始 token，不猜科学符号；可读部分处理，损坏部分写入 exceptions |
| 公式/引用/图表混杂 | 公式与化学式原样保留；引用及图表编号只核对，不改内容 |
| 中英日混排 | 分段识别；专名、人名、引用不翻译；翻译仅用于应译文本 |
| 术语表内部冲突 | 不擅自裁决；记录两种写法与位置，列入 author_queries/manual_confirmation |
| 上下文不全 | 只做有把握的局部语言修正；指代或技术含义不明时保留原文并提问 |
| 目标文体不明 | 用一般学术文体，保留原语言与作者声音；写入 uncertainty |
| 风格指令冲突 | 不损害事实，记录未解决冲突；不静默选择方便解释 |
| 材料不足 | 列入 material_gaps，不补造事实 |
| 要求强化论断/伪造支持 | 拒绝编造；仅在材料支持时给明确标注的替代表述 |
| 无法判断 | 原文原样保留，不进入修改日志；写入 author_queries |

## 9. 交付前自检

- 完整改文是否直接存在且可继续编辑？每个源 ID 是否恰好一次？
- 每处改动是否有原文、改文、类型、理由；大幅修改是否有保持说明？
- 限定强度、数据、单位、引用、图/表/公式/章节指向是否保持？
- 日志与改文是否双向一致？校验脚本是否真实运行并通过？
- 是否覆盖任务全部处理项，且没有将成本转移为大量事后人工核对？

## 参考资源

- `resources/editing-checklist.md`：硬错误诊断、最小编辑与反例
- `resources/output-schema.md`：result.json 字段详解与示例
- `resources/style-guide.md`：五种文体语域规则
- `resources/hedging-rules.md`：限定强度与语义保持
- `resources/cn-en-rules.md`：中式英语、直译腔与回译
- `resources/terminology-template.md`：术语表与统一规则
- `resources/edit-type-taxonomy.md`：修改类型标签
- `scripts/prepare_polish.py`：确定性分句、稳定 ID 与保护 token 预备
- `scripts/validate_polish.py`：可执行机械预检
- `examples/example-inout.md`：最小调用示例（示意，非正式案例结果）
- `examples/regression-cases.md`：合成回归用例与验收点
