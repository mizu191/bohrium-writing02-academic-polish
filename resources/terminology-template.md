# 术语表格式与统一规则（terminology-template）

术语表驱动的全篇一致性回扫是本 Skill 的核心能力。每一条术语记录一个概念，统一其所有写法。

## 术语表格式

Markdown 表格，列固定：

```markdown
| 概念中文 | 概念英文（规范写法） | 缩写 | 首次出现（全称定义） | 其他同义/变体（不再使用） | 位置/来源 |
|---|---|---|---|---|---|
| 透射电子显微镜 | transmission electron microscopy | TEM | transmission electron microscopy (TEM) | TEM 显微镜、电镜 | 原文§2.1 |
| 密度泛函理论 | density functional theory | DFT | density functional theory (DFT) | Density Functional Theory、DFT 方法 | 原文引言 |
```

## 统一规则

1. **同一概念全篇一种写法**：英文术语统一为规范全称（小写，专有名词除外），缩写统一大写；中文术语统一一种译法。
2. **缩写首次出现**：正文第一次出现写 `全称 (缩写)`，其后只写缩写；图表题注若独立出现，按期刊惯例（首次仍定义或视为已定义，以输入规则为准）。
3. **大小写与连字符**：`state-of-the-art`（定语）、`first-principles`、`machine learning`（不加连字符，名词性）等按领域惯例；不确定时保留原文并标注。
4. **同义混用处理**：`TEM 电镜`、`透射电镜`、`电子显微镜` 若指同一概念，统一为一个；但不同概念不强行合并（`SEM` 与 `TEM` 是两种）。
5. **跨章节漂移**：引言用 `DFT`，方法用 `density-functional theory`，讨论用 `D.F.T.` → 全部统一为首次出现的规范形式。
6. **术语表冲突**：输入表内同一概念两种写法并存、或输入表与原文冲突时，**不擅自裁决**，标 `term_conflict` 列入 manual_confirmation。

## 建立流程

1. 扫描原文，收集候选术语（中英文对照、缩写、大小写变体）。
2. 合并同义候选为一条；为每条确定“规范写法”。
3. 若输入已给术语表，以输入表为准合并；冲突项标记。
4. 回扫全文执行统一；每处统一动作记入 `terminology_changes`。
