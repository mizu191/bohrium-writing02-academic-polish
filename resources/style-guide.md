# 五种文体的语气与语域规则（style-guide）

不同文体的“说得像”标准不同。改前先确定 `genre`，再套用对应规则；`genre` 缺失时采用一般学术文体，保留原语言与作者声音，并在 uncertainty 标注，不默认改成期刊论文。

## journal_paper（期刊论文）

- 客观、精确、克制；识别 `very / quite / extremely / obviously / surprisingly` 等主观强化，但不得借删词削弱原意；需要调整时保持同等强度或列入 author_queries。
- 结论用现在时，实验过程用过去时；避免时态来回漂移。
- 不擅自把 `we believe` 改成 `we found` 或直接事实陈述；只有在原文证据和文体明确支持时才调整，并保留原有不确定性。
- 识别 `always / never / completely / absolutely / undoubtedly / it is certain that` 等绝对化表述；不得仅为语域而削弱结论，疑似过强时列入 author_queries。
- 口语/宣传词按语境换成精确表达；`good/bad` 等若承载评价强度，改写后不得增减该强度。

## thesis（学位论文）

- 允许比期刊稍详细的方法与背景展开，但结论同样要克制。
- 章节之间术语、缩写、符号必须一致（见 terminology-template）。
- 保持第一人称限定用法（`we / 本研究`），不擅自改人称。

## grant_proposal（基金申请书）

- 中译英时尤其避免直译腔：中文“本项目拟…”“本研究旨在…”翻译成英文时主语与信息重心重排，避免逐词 `this project plans to...` 的句式。
- 明确区分“计划要做”（future/plan）与“已证实”（established）；不得把计划写成已完成。
- 避免宣传化：`world-leading / first-ever / groundbreaking` 如非原文声称则删除；原文确有且属申报策略，保留并记录。
- 术语与领域惯例一致；缩写首次出现定义。

## review_response（审稿回复）

- 语气礼貌、明确、点到即止；不卑不亢，不新增攻击性/情绪化措辞。
- 保留审稿人意见原文（引用部分原样），回复针对具体点，不整段重写。
- 改动说明写“我们在正文第 X 段做了……”，不夸大改动范围。

## abstract（英文摘要）

- 高度精炼；消除冗余名词化（见 cn-en-rules）。
- 一句话一个信息重心；长句只有在修饰歧义、层级混乱或理解负担明显时才切分，不为追求短句而重写。
- 结论的限定强度与原摘要完全一致，尤其不能把 `suggest/indicate` 升级为 `demonstrate/prove`。

## 通用规则

- 学术语域：不用感叹号、不用口语缩略（`don't` → `do not`）、不用 `etc.` 滥用（列全或写 `and others` 视期刊习惯）。
- 百分号/数字单位/符号按期刊惯例统一（`%` 前后空格、`p` 斜体等，以原文或输入规则为准）。
- 逻辑连接词：`therefore / however / furthermore` 不滥用；保留并理清已有主题句，不为“结构完整”而新增原文没有的主题或论点。
