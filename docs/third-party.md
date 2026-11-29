# 第三方来源与署名

> 本仓**不打包**任何第三方代码或二进制；`tools/` 下的安装物不入库（见 `.gitignore`）。
> 下表区分「随仓分发的引用内容」与「仅开发/验证期使用的工具」，避免把「测试过」写成「依赖」。

## 1. 随仓分发的引用内容

| 来源 | 用在哪 | 许可 | 形式 |
| --- | --- | --- | --- |
| [chinese-de-ai-writing](https://github.com/tangwenwen-md/chinese-de-ai-writing)（Tang Wenwen） | `references/writing.md` 的四条硬约束（信息守恒 / 不改强度 / 尊重文体作者 / 少改）、A/B/C 分级、四步流程；`assets/WRITING-STYLE.template.md` 的结构 | MIT（仓内 `tools/chinese-de-ai-writing/LICENSE` 已核对：MIT，Copyright (c) 2026 Tang Wenwen） | 规则转写与改写，未复制其扫描器代码 |

若未来复制该项目的 `zh_ai_scan.py` 或其它源码，必须同时保留 MIT 许可全文与版权行——目前没有这样做。

## 2. 仅开发/验证期使用（不随仓分发）

| 工具 | 版本（实测） | 许可 | 用途 | 是否入库 |
| --- | --- | --- | --- | --- |
| [agnix](https://www.npmjs.com/package/agnix) | 0.61.0（本地）/ 0.62.0（registry） | MIT OR Apache-2.0（`npm view agnix license`） | 可选的 skill 静态校验；缺失时 `check.py` 记 SKIP | 否 |
| [agents-doc](https://www.npmjs.com/package/agents-doc) | 0.4.0 | MIT（`npm view agents-doc license`） | 对照实验：单一真源 → 多 harness 编译 | 否 |
| hwiki（Otto Sulin） | 实测版本见 `lab/reports/STATE.md` | MIT（`tools/hwiki/LICENSE` 已核对） | 检索性能实测（FTS5） | 否 |
| Hermes | 0.23.1 | **未核实**（本机安装目录无 LICENSE 文件） | 记忆写入/召回/审批闭环实测 | 否 |

「未核实」不等于「无许可」；在把它列为依赖或随仓分发之前，必须先确认许可。

## 3. 观点与资料引用（非代码）

以下只作为规则依据被引用，未复制正文：

- lieflat-less-ai-tone 的 26 条流行判据复核（1,169 篇 / 约 520 万汉字）——<https://www.mocha.wang/blog/ai-tone-editing-checklist>
- 编辑学分层（line / copy / developmental editing）——<https://editors.ca/publications/professional-editorial-standards/stylistic-editing/>
- Google 开发者文档风格（tone）——<https://developers.google.com/style/tone>
- 风格迁移评测（style strength / content preservation / naturalness）——ACL Findings 2025

## 4. 维护规则

1. 新增「随仓分发」的第三方内容：更新本表 + 保留许可全文 + 在 `CHANGELOG.md` 记一行。
2. 新增「仅验证」的工具：在本表登记许可；未核实的写「未核实」，不许写「MIT」。
3. 任何第三方二进制都不进 `skills/`；脚本只按需调用外部命令，并把缺失当作 SKIP。
