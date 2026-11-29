---
slug: writing-register
topic: 写作
date: 2026-11-28
accessed: 2026-11-28
status: backfilled
---

# 写作 register 与"去 AI 味"：哪些判据有证据

> 一句话结论：词表替换、句长整齐、删设问这类"去 AI 味"手法大多没有证据；能站住的是**先定文体、少改、信息守恒**。

## 1. 问题

给"主写项目"的 agent 一套可执行的写作规范：哪些流行判据有数据支撑，哪些只是风格偏好；扫描器该做什么、不该做什么。给 SKILL 的 `references/writing.md` 找依据。

范围外：不做中文生成模型评测，不承诺"AI 检测率下降"。

## 2. 结论

### 采纳

- **先定 register**：知识笔记 / 工作文档 / 作业的验收标准不同，不先定就不改（#4 #10 #11 的共识）。
- **少改、信息守恒**：编辑学里 line editing 最接近保留作者声音，developmental 整篇重写最远（#3）。
- **A 实测 / B 共识 / C 不要做** 三级证据标注；没有证据的写法不进 A（#2 的框架）。
- **自动指标不能替代人评**：风格迁移评测要同时看 style strength、content preservation、naturalness（#4）。
- **扫描器只报告不打分**：项目内固定版本 + manifest（#5）；Vale 支持中文，但不应自动改稿。

### 不采纳

- **词表替换 / 句长刻意不齐 / 删设问 / 删比喻**：单一来源统计显示这类判据多数不成立（#1），且会破坏信息与语气。
- **用"AI 检测率"当验收**：没有可靠指标；本仓明确不承诺。
- **把风格页写成全局规则**：风格是项目级的（茶话会 ≠ 周报 ≠ 作业），全局只放"先定 register"这条行为。

### 边界（未验证）

- "26 条判据只有 11 条成立"来自单一博客的统计（#1），**未独立复核**；本仓只把它当"别迷信词表"的证据，不当精确比例。
- 各 URL 的访问日期以原记录为准（2026-11-28），本次回溯**未复跑**，页面可能已变。
- LLM judge 校准（#9）只读了摘要，没有落地实现。

## 3. sources

| # | title | publisher | url | accessed | 取到 |
| --- | --- | --- | --- | --- | --- |
| 1 | AI tone editing checklist（1,169 篇 / 约 520 万汉字统计） | mocha.wang | <https://www.mocha.wang/blog/ai-tone-editing-checklist> | 2026-11-28 | 仅摘要 |
| 2 | chinese-de-ai-writing（MIT） | GitHub / tangwenwen-md | <https://github.com/tangwenwen-md/chinese-de-ai-writing> | 2026-11-28 | 仅摘要 |
| 3 | Professional editorial standards: stylistic editing | Editors Canada | <https://editors.ca/publications/professional-editorial-standards/stylistic-editing/> | 2026-11-28 | 仅摘要 |
| 4 | Findings of EMNLP 2025（style transfer evaluation） | ACL Anthology | <https://aclanthology.cn/2025.findings-emnlp.1175/> | 2026-11-28 | 仅摘要 |
| 5 | Vale: `Lang = zh` / installation | Vale Docs | <https://docs.vale.sh/keys/lang> | 2026-11-28 | 仅摘要 |
| 6 | Demystifying evals for AI agents | Anthropic | <https://www.anthropic.com/research/demystifying-evals-for-ai-agents> | 2026-11-28 | 仅摘要 |
| 7 | Eval skills | OpenAI Developers | <https://developers.openai.com/blog/eval-skills> | 2026-11-28 | 仅摘要 |
| 8 | Agent evals | LangChain | <https://www.langchain.com/resources/agent-evals> | 2026-11-28 | 仅摘要 |
| 9 | LLM judge calibration | MLflow | <https://mlflow.org/articles/llm-judge-calibration/> | 2026-11-28 | 仅摘要 |
| 10 | Google developer documentation style: tone | Google | <https://developers.google.com/style/tone> | 2026-11-28 | 仅摘要 |
| 11 | How to create a knowledge base style guide | Document360 | <https://document360.com/blog/create-knowledge-base-style-guide/> | 2026-11-28 | 仅摘要 |

## 4. 可引用片段

> "line editing 最接近作者声音；copyediting 更轻；不要 developmental 整篇重写。" —— #3（转述，非原文引文）

> "LLM judge 必须先用人类标签校准，不能当唯一证据。" —— #6 #9（综合转述）

我的转述：能落地的只有三条——先定文体、少改、把证据分级；其余"去 AI 味"技巧多半是把风格偏好伪装成规则。

## 5. 落地

- `references/writing.md`：register、A/B/C、四条硬约束、低损编辑、项目级扫描器。
- `assets/WRITING-STYLE.template.md`、`assets/WHEEL-MANIFEST.template.json`。
- 硬规矩 13（写作先定 register）。
- 试点记录与"AI 检测率不承诺"的边界写在 README「写作」段。

## 6. 可写成什么笔记

- 标题：去 AI 味：哪些是真规则，哪些是口味
- 钩子：26 条流行判据只有 11 条站得住——但真正该记的不是比例，而是"先定文体、少改、信息守恒"。
