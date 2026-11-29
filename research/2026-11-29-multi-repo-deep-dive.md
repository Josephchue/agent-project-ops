---
slug: multi-repo-deep-dive
topic: 跨仓协同
date: 2026-11-29
accessed: 2026-11-29
status: draft
---

# 多节点协同：Pass B 逐子题取证

> 按 `2026-11-29-multi-repo-map.md` 的 18 个子题逐条取证。每条给：结论 / 出处 / 取舍 / 落点。
> 单源标「单源」；没取到全文的标「仅摘要」；没查的标 UNVERIFIED。

## 1. 结论速览

### 要加的（1.9）

- 失败消息要有落点：`inbox/failed/`（投递失败）与 quarantine（内容坏），C18 报数，绝不静默丢。
- 节点退役：`peers.json` 加 `status` + `retired_at`；retired 仍被 `consumes` 引用 → WARN。
- 退役日期机器可读：`deprecated` + `sunset` 字段（借 RFC 8594/9745 的语义），过期 → WARN。
- 兼容层改叫 **expand/contract** 三步，写清「何时删旧的」判据。
- 跨节点矩阵：一个只读脚本，一次列出所有节点「声明版本 vs 实测」。
- 追溯：一次跨节点变更只用一个 id，从通告贯到回执（不引 W3C traceparent）。
- 人当发送者：`from: human:<名字>` + `source: manual`，与 agent 区分。

### 不采纳（写清为什么）

- 消息签名/重放防护（nonce + 时间窗）：同机同用户，攻击面是「整台机器已失守」；加了只是仪式。
- SLSA L2+ 签名构建：L1（来源可查）已覆盖我们的需求。
- 分布式租约/文件锁：单写者是纪律 + worktree 隔离，不是并发原语。
- 消息中间件 / CloudEvents 全套属性：文件信箱够用，只借 `id/source` 语义。

### 没查（UNVERIFIED）：缓存失效与重建（C1）、回滚演练（D3）——留 1.10。

## 2. A 身份与发现

| # | 结论 | 出处 | 取舍 | 落点 |
| --- | --- | --- | --- | --- |
| A1 | 服务注册表的核心是「注册 / 注销 / 健康检查」；节点下线必须显式 deregister，否则清单留死路径 | microservices.io Service registry（仅摘要） | 我们用文件清单，不引注册中心；用 `status`/`retired_at` 补注销 | 1.9 |
| A2 | **身份在传输层，不在消息体**：A2A 明说 payload 不带身份，认证靠 HTTP 层 | A2A Enterprise Features（原文） | 所以 `from` 是声明、不是认证；真身份=谁有写权限。只在文档写清，不加签名 | 1.9 文档 |
| A3 | 授权按「技能/范围」粒度，未认证与越权要分开（401 vs 403） | A2A（同上） | 已有「一 agent 一 token + 写白名单」；补一句：共用 token 时用 `writes/` 记行归属 | 1.9 文档 |

## 3. B 通信语义

| # | 结论 | 出处 | 取舍 | 落点 |
| --- | --- | --- | --- | --- |
| B1 | 幂等靠 `source + id`：同 source+id 的重投视为重复 | CloudEvents 规范（原文） | 我们的 `processed/` 就是去重账本（按 id 查），不另建 | 1.9 文档 |
| B2 | **失败必须有去处**：投递失败 → 死信；内容坏 → 无效消息通道；两者都不静默丢 | EIP Dead Letter Channel + HELIX 摘要（仅摘要） | 加 `inbox/failed/` 与 `inbox/quarantine/`；C18 报数 | 1.9 检查 |
| B3 | 触发点只有「开工扫」不够，后台/cron 也要有扫描位 | 无外部来源（本机实践） | 写清两个触发：会话开工 + 定时任务 | 1.9 文档 |
| B4 | 消息最小必填集：`id` / `source` / `type`（CloudEvents 的必填项） | CloudEvents（原文） | 我们取 `id/from/to/source` 四项，不引 `specversion` | 1.9 文档 |

## 4. C 事实与状态

| # | 结论 | 出处 | 取舍 | 落点 |
| --- | --- | --- | --- | --- |
| C1 | 缓存/派生数据的失效与重建，这一轮没查 | — | UNVERIFIED | 1.10 |
| C2 | 对账 = desired vs live 的 diff 循环（GitOps reconciliation） | Argo CD concepts / diff strategies（仅摘要） | 学业 OS 的闸门本质就是这个循环；文档统一叫 reconcile，不新造 | 1.9 文档 |
| C3 | 真租约要 lease + fencing token，文件锁不足以当并发原语 | NestJS locks / 分布式锁教程（仅摘要） | 单机单用户不做分布式锁；单写者=开工确认 + worktree 隔离 | 1.9 文档 |

## 5. D 变更与版本

| # | 结论 | 出处 | 取舍 | 落点 |
| --- | --- | --- | --- | --- |
| D1 | expand/contract：先加新形状，迁移消费者，确认无依赖再删旧 | MinimumCD / Prisma / Liquibase（仅摘要） | 把「兼容层」改叫三步，并写「删除判据」 | 1.9 文档 |
| D2 | 发布列车缺「编号 + 时间窗」；列车本身无标准，靠团队约定 | 无外部标准（WW round100.1 为实证） | 我们补：通告编号 + 回执截止日 | 1.9 |
| D3 | 回滚演练这一轮没查 | — | UNVERIFIED | 1.10 |
| D4 | 退役要机器可读：`Sunset`（RFC 8594）与 `Deprecation`（RFC 9745）两个头 | RFC 8594 / RFC 9745（原文摘要） | 契约/peers 加 `deprecated`、`sunset` 字段；过期 C18 报 | 1.9 检查 |

## 6. E 信任与安全

| # | 结论 | 出处 | 取舍 | 落点 |
| --- | --- | --- | --- | --- |
| E1 | SLSA L1 = 有 provenance（来源可查）；L2 要签名，L3 要加固构建 | SLSA build track（原文） | 我们停在 L1：git commit + `source` 字段；签名对同机无意义 | 1.9 文档 |
| E2 | 泄露旁路不只是 secret 文件：日志、截图、回执正文、路径 | 本会话事故（公开仓历史含本机路径） | 回执/inbox 正文禁写绝对路径与 token 值；C19 已查归档 | 1.9 文档 |
| E3 | 重放防护的通用做法：时间戳窗口（常见 5 分钟）+ nonce 去重 | INK Protocol / 请求签名指南（仅摘要） | 同机同用户无跨信任边界 → 不采纳，写清理由 | 不采纳 |

## 7. F 可观测与维护

| # | 结论 | 出处 | 取舍 | 落点 |
| --- | --- | --- | --- | --- |
| F1 | 漂移检测 = 定期比 desired vs live；自动同步要人批准才敢开 | Argo CD（仅摘要）+ C18 现状 | 先做只读矩阵，不做自动修 | 1.9 |
| F2 | 追溯靠一个关联 id 贯穿（W3C `traceparent` 是最通用的形态） | W3C Trace Context（原文摘要） | 不引 traceparent；简化为「通告 id = 回执 id = batchId 前缀」 | 1.9 文档 |
| F3 | 决策记录用 ADR 五段：标题 / 状态 / 背景 / 决定 / 后果 | Nygard 2011 / adr.github.io（原文） | 我们已有 decisions.md，补「后果」一段即可 | 1.9 文档 |

## 8. 与预判 Top 5 的对照

| 预判缺口 | 结论 | 落点 |
| --- | --- | --- |
| 失败消息没落点 | 成立；EIP 的死信/无效通道是标准答案 | `inbox/failed/` + C18，1.9 |
| 没有跨节点矩阵 | 成立；GitOps 的 diff 循环可直接借用 | 只读矩阵脚本，1.9 |
| 通告/回执无时间窗 | 成立；标准里没有，靠约定 | 通告带 `deadline`，1.9 |
| 节点退役无流程 | 成立；注册表模式要求显式注销 | `status`/`retired_at` + C18，1.9 |
| 人当发送者没标法 | 成立 | `from: human:<名字>` + `source: manual`，1.9 |

## 9. sources

| # | title | publisher | url | accessed | 取到 |
| --- | --- | --- | --- | --- | --- |
| 1 | Enterprise Features（身份在传输层） | A2A Protocol | <https://a2a-protocol.org/latest/topics/enterprise-ready/> | 2026-11-29 | 全文 |
| 2 | CloudEvents specification（source + id 唯一） | CloudEvents | <https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md> | 2026-11-29 | 仅摘要 |
| 3 | Dead Letter Channel | Enterprise Integration Patterns | <https://www.enterpriseintegrationpatterns.com/patterns/messaging/DeadLetterChannel.html> | 2026-11-29 | 仅摘要 |
| 4 | Expand and Contract | MinimumCD | <https://beyond.minimumcd.org/docs/foundations/evolutionary-coding/expand-and-contract/> | 2026-11-29 | 仅摘要 |
| 5 | RFC 8594 The Sunset HTTP Header Field | IETF | <https://www.rfc-editor.org/info/rfc8594/> | 2026-11-29 | 仅摘要 |
| 6 | RFC 9745 The Deprecation HTTP Response Header Field | IETF | <https://www.rfc-editor.org/rfc/rfc9745.pdf> | 2026-11-29 | 仅摘要 |
| 7 | SLSA Build track basics | slsa.dev | <https://slsa.dev/spec/v1.2/build-track-basics> | 2026-11-29 | 仅摘要 |
| 8 | W3C Trace Context | W3C | <https://www.w3.org/TR/trace-context/> | 2026-11-29 | 仅摘要 |
| 9 | Argo CD concepts / Diff strategies | AWS / Argo | <https://argo-cd.readthedocs.io/en/latest/user-guide/diff-strategies/> | 2026-11-29 | 仅摘要 |
| 10 | Documenting Architecture Decisions | Michael Nygard | <https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions> | 2026-11-29 | 仅摘要 |
| 11 | Distributed locks（lease + fencing token） | NestJS | <https://docs.nestjs.com/reliability/locks> | 2026-11-29 | 仅摘要 |
| 12 | Replay Protection（时间窗 + nonce） | INK Protocol | <https://ink.tulpa.network/spec/replay-protection/> | 2026-11-29 | 仅摘要 |
| 13 | Service registry pattern | microservices.io | <https://microservices.io/patterns/service-registry.html> | 2026-11-29 | 仅摘要 |
| 14 | Multi-Agent Collaboration Mechanisms: A Survey | arXiv | <https://arxiv.org/abs/2501.06322> | 2026-11-29 | 仅摘要 |

## 10. 可引用片段

> "No Identity in Payload … Identity is established at the transport/HTTP layer." —— #1
>
> "Producers MUST ensure that `source` + `id` is unique for each distinct event." —— #2
>
> "Failed and invalid messages have a destination — never a silent drop." —— #3（转述，非原文）
>
> "The primary defense is a timestamp included in the signature … a common tolerance is 5 minutes." —— #12（转述）

## 11. 可写成什么笔记

- 标题：多节点协同真正难的不是契约，是失败与退役
- 钩子：18 个子题查下来，能落地的只有 7 条；其余 4 条明确不做、3 条承认没查。
