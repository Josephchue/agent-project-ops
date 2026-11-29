---
slug: reconcile-and-rollback
topic: 跨仓协同
date: 2026-11-29
accessed: 2026-11-29
status: draft
---

# 1.10 输入：派生数据的失效，与回滚演练

> 补 Pass B 里标 UNVERIFIED 的两条（C1 缓存失效与重建、D3 回滚演练）。只做设计输入，不写码。

## 1. 结论

### 派生数据（C1）

1. **派生必须带两样东西：来源 + 生成时间**（`derived_from: <fact>@<version>` + `at`）。没有这两样的缓存，出了漂移无法判断"落后"还是"错"。
2. **失效按"来源版本变化"，TTL 只做兜底**。FB 的经验：失效是"某个东西必须执行的动作"，依赖跟踪往往比缓存逻辑本身更难。
3. **只允许单源派生**（一个缓存一个 owner）。多源依赖图在我们这个量级是净成本，也最容易出现"两个源都变、缓存不知道听谁"。
4. 落地建议：`peers.json` 的 `dist`/缓存条目加 `derived_from` + `at`；C18 检查这两项缺失 → WARN；矩阵显示"派生落后于源"。

### 回滚演练（D3）

1. **没演练过的备份等于没有备份**：恢复必须验证完整性（行数/最新行）与时效（RTO）。AWS REL09-BP04 的口径：恢复要在目标时间内完成、数据完整、丢失不超 RPO。
2. **演练三要素**：稳态假设（before/after 同一指标）、爆炸半径（只在副本/临时目录）、停止条件（失败即停，不现场修）。
3. **跨节点顺序**：回滚与上线**反向**——先回消费方，再回生产方；回完用矩阵确认版本回到声明的那个。
4. 落地建议：`peers.json` 加 `ops.last_drill`（日期）；C18 在超过 90 天未演练时 WARN；演练记录写进回执（命令 + 结果 + 用时）。

## 2. 出处

| # | 结论 | 出处 | 取到 |
| --- | --- | --- | --- |
| 1 | 缓存不持有真源；失效是必须执行的动作，依赖跟踪常比缓存逻辑更难 | Meta Engineering, *Cache made consistent* | 仅摘要 |
| 2 | 缓存 = 部分物化视图；一致性要显式设计 | uvdn7, *Caching Partially Materialized Views Consistently* | 仅摘要 |
| 3 | 备份必须周期性恢复验证；恢复要满足 RTO/RPO 且数据完整 | AWS Well-Architected REL09-BP04 | 仅摘要 |
| 4 | 未演练的备份可能恢复失败；演练要验证行数与最新数据 | sensorloop, *Restore and rollback drills* | 仅摘要 |
| 5 | Game day 要有稳态假设、爆炸半径、停止条件 | DEV, *How to Test Failover…* | 仅摘要 |

## 3. 与现有规范的关系

- 与 M1（一个事实一个 owner）一致：派生只是读模型，不能反向成为真源。
- 与「对账 = desired vs live 的 diff」一致：派生落后就是 diff 不为空，矩阵负责显示。
- 与真规矩 16（没回执 = 没完成）一致：演练也要有回执，否则只是"练过了"。

## 4. 不做什么

- 不建多源依赖图 / 缓存标签系统：单机项目，收益不抵维护。
- 不做生产环境混沌实验：没有生产。
- 不引入 RTO/RPO 数字指标：我们只记"用了多少分钟"和"是否通过"，不包装成 SLA。

## 5. 落点

- 1.10 设计（不写码）：`derived_from` / `ops.last_drill` 两个字段 + C18 两条检查 + 矩阵一列。
- 到 1.10 再补红样本；本文件只作为设计输入。

## 6. sources

| # | title | publisher | url | accessed | 取到 |
| --- | --- | --- | --- | --- | --- |
| 1 | Cache made consistent | Meta Engineering | <https://engineering.fb.com/2022/06/08/core-infra/cache-made-consistent/> | 2026-11-29 | 仅摘要 |
| 2 | Caching Partially Materialized Views Consistently | uvdn7 | <https://uvdn7.github.io/caching-partially-materialized-views-consistently/> | 2026-11-29 | 仅摘要 |
| 3 | REL09-BP04 Perform periodic recovery | AWS Well-Architected | <https://docs.aws.amazon.com/wellarchitected/latest/framework/rel09-bp04.html> | 2026-11-29 | 仅摘要 |
| 4 | Restore and rollback drills | sensorloop | <https://sensorloop.dev/loops/backup-restore-rollback/> | 2026-11-29 | 仅摘要 |
| 5 | Game days and region-failure drills | DEV Community | <https://dev.to/noahcontrolplane/how-to-test-failover-without-taking-production-down-game-days-chaos-experiments-and-a-mem> | 2026-11-29 | 仅摘要 |

## 7. 可引用片段

> "A cache doesn't hold the source of truth … cache invalidation describes the process of actively invalidating stale entries when data in the source of truth mutates." —— #1（转述）
>
> "A backup never restored may not restore on the day it is needed, and then the data is lost." —— #4（转述）

## 8. 可写成什么笔记

- 标题：缓存与备份的共同点：不演练就等于没有
- 钩子：两条"以后再说"的规范缺口，其实都能落成两个字段 + 两条检查。
