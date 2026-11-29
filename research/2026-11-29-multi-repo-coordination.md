---
slug: multi-repo-coordination
topic: 跨仓协同
date: 2026-11-29
accessed: 2026-11-29
status: final
---

# 多仓/多节点协同：成熟做法里哪些能搬，哪些不能

> 一句话结论：跨仓协同的可靠部分只有三件——**契约是文件、握手是事实、回执才算完成**；重型契约测试框架不值得上。

## 1. 问题

本机出现了三类节点（应用仓、控制台/vault、第三方 agent runtime）外加技能副本分发，各有各的协议。要回答：业界有哪些成熟机制、哪些适合单人单机、哪些是过度设计；同时给 SKILL 的新硬规矩和 doctor 检查找依据。

范围外：不评估商业化平台（PactFlow / Factory 产品本身），不比较具体 SDK。

## 2. 结论

### 采纳

- **契约先于实现，且契约是文件**（#4）。一条接口要能脱离对方仓库被实现与验证；版本随契约走。
- **一侧拥有权威契约，另一侧消费**（#4 原话）。直接支撑"一个事实一个 owner"。
- **握手高于文档**：运行时的 `ping`/`whoami` 才算事实。这一条来自本机事故（见 §4 末），业界文章只提供"capability/version handshake"的同类做法。
- **变更顺序**：契约/兼容 → 生产方 → 消费方 → 拆旧（#1）。每个仓一个窄验收 + 一个跨仓集成检查。
- **outbox + 审批/回执**：先落库再发消息（#5）；提案状态与执行状态分开（#8）。对应本机"提案 → 批准 → 任务卡 → 回执"。
- **单写者要按资源声明，并承认它没有强制力**（#7）：MUTEX.md 自己写清"无身份、无强制、无原子性、无验证"，所以只能当审计线索，不能当锁。

### 不采纳

- **Pact Broker / 消费者驱动契约框架**（#3）：多仓才需要 Broker 共享契约，单人单机维护成本 > 收益。只保留"消费者声明依赖版本"这一半，用 `peers.json` + 回执实现。
- **`components.lock` 式集成仓**（#2）：需要 CI 常驻与多组件矩阵；本机是三个节奏不同的项目，先做清单与握手即可。
- **纯 Markdown 口头锁**（#7）：无强制力，只在"端口/临时目录"这类低风险资源上允许。
- **合仓**（#6）：发布节奏不同（vault 每日、app 按轮次、runtime 第三方），合仓只会集中风险。
- **Changesets 式联动版本**（#9）：适合多包同仓发布，本机是异构项目，版本以各自 manifest 为准。

### 边界（未验证）

- GitHub Well-Architected 的 polyrepo 页抓取失败（#10），只拿到搜索摘要，未读全文。
- 没有做真实的多机并发实验；"单写者"结论来自本机事故与本机协议，不是压测数据。
- Hermes 的具体信任实现只读了它自带文档，没有读源码。

## 3. sources

| # | title | publisher | url | accessed | 取到 |
| --- | --- | --- | --- | --- | --- |
| 1 | Cross-repository coding agent coordination | Factory | <https://factory.com/articles/cross-repository-coding-agents> | 2026-11-29 | 全文 |
| 2 | Implementing polyrepo engineering | GitHub Learn (Well-Architected) | <https://learn.github.com/well-architected/architecture/recommendations/implementing-polyrepo-engineering> | 2026-11-29 | 仅摘要 |
| 3 | FAQ / Consumer-Driven Contract Testing | Pact Docs / APIScout | <https://docs.pact.io/faq> | 2026-11-29 | 仅摘要 |
| 4 | How to define and evolve contracts between components | Spec Kit Docs | <https://github.github.io/spec-kit/how-to/contract-driven-development.html> | 2026-11-29 | 全文 |
| 5 | Pattern: Transactional outbox | microservices.io | <https://microservices.io/patterns/data/transactional-outbox.html> | 2026-11-29 | 仅摘要 |
| 6 | Monorepo vs polyrepo decision record | WhyChose | <https://whychose.com/blog/monorepo-polyrepo-decision-record> | 2026-11-29 | 仅摘要 |
| 7 | MUTEX.md — coordination of autonomous coding agents | mutex.md | <https://mutex.md/> | 2026-11-29 | 全文 |
| 8 | Designing a Human-in-the-Loop Agent Workflow | ofeng.org | <https://ofeng.org/posts/designing-hitl-agent-workflow/> | 2026-11-29 | 仅摘要 |
| 9 | Linked Packages | Changesets | <https://changesets.dev/guide/linked-packages> | 2026-11-29 | 仅摘要 |
| 10 | GitHub Well-Architected（polyrepo 页） | GitHub Learn | <https://learn.github.com/well-architected/architecture/recommendations/implementing-polyrepo-engineering> | 2026-11-29 | 抓取失败 |

## 4. 可引用片段

> "A useful order is contract and compatibility, producer changes, consumer changes, then removal of the old path." —— #1

> "Repository-local tests can all pass while the combined system fails." —— #1

> "One side owns the authoritative contract; the other consumes it." —— #4

> "Do not silently synchronize everyone to 'latest'." —— #4

> "It has no enforcement." / "No identity … No enforcement … No atomicity … No verification." —— #7

> "The most important design decision is to separate workflow execution state from business approval state." —— #8

我的转述：这些材料共同指向一个最小组合——清单（谁拥有什么）+ 版本化契约 + 运行时握手 + 变更顺序 + 回执；其余（Broker、集成仓、联动发版）在单人单机场景是净成本。

本机实证（非网络来源，作为设计输入）：文档写"写范围只勾一个分类"而 `whoami` 实测可写四个分类且允许新建；同一对象的固定 uuid 与接口随机 id 导致回退重复建；规则同时写在 runtime 的边界文件与项目 AGENTS 而互相矛盾。

## 5. 落地

- 新分册 `references/multi-repo.md`：M1–M5 不变量、N0–N5 生命周期、反例表。
- 硬规矩 15（归属与握手）、16（变更列车与回执）、17（调研留档）。
- doctor `C18 多节点边界`（owner 唯一 / 契约在手 / 版本漂移 / 副本 hash / 密钥禁区）与 `C19 调研归档`。
- 模板 `assets/PEERS.template.json`、`assets/RESEARCH.template.md`。

## 6. 可写成什么笔记

- 标题：跨仓协作真正需要的只有五件事
- 钩子：把"两个仓版本对不上"拆成可检查的五条，而不是再写一份流程文档。
