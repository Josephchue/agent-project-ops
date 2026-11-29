---
name: agent-project-ops
description: "Design, scaffold, audit, and maintain long-running agent projects: Obsidian/knowledge bases (知识库), control consoles with external writes (控制台), dev repos (开发项目), one-off deliverables like homework/PPT/pre (一次性交付), and team repos (团队协作). Use when starting or refactoring AGENTS.md, HANDOFF, ledgers, gates, or doctor checks; when a project feels drifted, handoffs are stale, or rules are ignored; when deciding what belongs in global vs project instructions; or when auditing memory, cost, and safety. 中文触发：agent 项目规范/维护/交接/AGENTS.md/台账/闸门/体检/知识库整理/周计划/PPT/作业交付."
license: MIT
metadata:
  version: "1.9.1"
  author: agent-project-ops contributors
---

# Agent 项目规范与维护（路由器）

> 一次只读你需要的那一分册。本文只放「判定 + 硬规矩 + 指路」，不复制细节。

## 0. 30 秒判定

| 你看到什么 | 类型 | 先读 |
| --- | --- | --- |
| 索引 + 笔记 + `.agent/`，人读为主 | 知识库 KB | `references/archetypes.md` §KB |
| `state.md` + 机器可读计划 + 外部系统写入 | 控制台 Console | §Console |
| `src/` + `tests/` + `HANDOFF` + 版本 | 开发 Dev | §Dev |
| `PLAN.md` + 硬约束 + 产物目录（作业/PPT/pre） | 一次性交付 One-off | §One-off |
| 多人、PR、权限矩阵、私密区 | 团队 Team | §Team |
| 两个仓/运行时共享同一份事实，或有外部写入 | 多节点（横向，不替代五类） | `references/multi-repo.md` |

判定顺序：**有没有外部写入 > 有没有代码 > 有没有硬截止**。拿不准时按 KB 起步，别一上来上全套；跨多仓/多运行时先定类型，再读 `multi-repo.md`。

## 1. 四层文件模型（所有类型共用）

| 层 | 放什么 | 位置 | 预算 |
| --- | --- | --- | --- |
| L0 常驻 | 每轮自动加载的决策与红线 | `AGENTS.md`（根 + 就近） | ≤2k token；>5k 必须拆 |
| L1 权威 | 按需读的流程/清单 | `.agent/README.md` 或 `docs/维护.md` | ≤300 行/篇 |
| L2 状态 | 现状、欠债、交接 | `state.md` / `HANDOFF` / 台账 | 现状 ≤20 行 |
| L3 证据 | 只追加：transcript、验收、决策、事故 | `.agent/sources/`、`docs/验收/` | 不进常驻 |

**一个事实只存一处**；其余位置只放指针。历史一行 + 指针，不改写历史记录。

## 2. 生命周期 × 类型（每格都要有产物）

| | S0 立项 | S1 日常 | S2 交付 | S3 交接 | S4 维护 | S5 归档 |
| --- | --- | --- | --- | --- | --- | --- |
| KB | 读者/边界/单一真相源 | 取→切→并→核→写 | 索引 + 出处 | 现状 6 行 | 断链/计数/GC | 冻结旧版 |
| Console | 状态机 + 外部系统 + 预算 | 读状态→基线→改→check | dry-run/apply/check 输出 | 三处一致 | 周/月体检 | 计划存档 |
| Dev | 目标/非目标/验收标准 | 单写者→基线→红→绿→提交 | 三件套 + 数字核对 | 交接键一致 | 维护轮 + GC | tag/冬眠说明 |
| One-off | 硬约束表 + 阶段门 | 默认推进 + 落盘 | 排练 + 清单 + 两种形态 | 文件交接 | 完成标记 | 只读 |
| Team | 权限矩阵 + 私密区 | 分支 + PR + 唯一入口 | 批准后推送 | 接手包 | 脱敏 + 权限复核 | 交接归档 |

> 跨节点/多仓时，每格再加三项：**归属**（这份事实谁是 owner）· **契约版本** · **回执**。见 `references/multi-repo.md`。

## 3. 硬规矩（17 条，每条有判据）

1. **常驻层按 token 算**：`AGENTS.md` 累计 ≤2k；>5k 必须拆。判据：doctor C1。
2. **一条事实一个落盘位置**；指针可以多，正文不行。判据：同段/同数字不在两处硬写。
3. **每条规矩可判**：机器可查，或写清「谁/何时看」；没有就不写。
4. **三态**：PASS / FAIL / **未验证**；查不了写未验证，不伪造通过。
5. **先证红再信绿**：自检工具要先能对坏样本报错。
6. **分级自主**：删文件、推送、写真实数据、花钱、改全局 → 先问；低风险可自动。禁止命令（`rm -rf` / `rm -r` / `rmdir /s` / `rd /s` / `del /s` / `Remove-Item -Recurse`）**含临时目录**；scratch 用显式单文件清理或保留。
7. **一批一会话 + 交接一致**：自动加载摘要 / 详细交接 / 台账同源；落后就等于没有。
8. **数字不手抄**：能算的算、能查的查；推断标「（推断）」。
9. **腐化是默认**：定期 GC 重复、陈旧、孤儿、死链、密钥。
10. **不建没读者的东西**：没判据、没读者、没触发时机的规则/文件/抽象层，一律不写。
11. **快照不是实时**：自动加载层在会话开始冻结；改完新开会话，或注明「下会话生效」。判据：`memory.md` §2。
12. **高风险写入先暂存**：AGENTS/全局配置/真实数据/删除/推送/花钱 → pending/diff + 人批准；一个工作区一个写者。唯一例外是 `.agent/inbox/`：多发送方各写一条、只追加、不进 git。判据：`memory.md` §3–4 + C18。
13. **写作先定 register**：主写项目先读 `writing.md`；按 register + A/B/C 低损编辑；项目级扫描器部署见 `wheels.md` §7。判据：风格页 / `.agent/tools.lock.json`。
14. **密钥分两档**：活凭证（生产 key / 真实口令 / 个人信息）只报位置并建议轮换，不改不复制；测试/示例密钥（fixture、文档示例、明显假值）可删除或脱敏，但不得复制值。处置档位写进 `report.json.unverified` 或报告。判据：C10 + 报告是否写明档位。
15. **跨节点先定归属与握手**：共享对象只能有一个 owner；接口要有机器可读契约；版本/端口/生效权限以 `ping`/`whoami` 为准，文档不算。判据：`peers.json` 无重复 owner（C18）+ 回执有握手输出。
16. **没回执 = 没完成**：跨节点变更走「通告 → 兼容 → 适配 → 回执 → 拆旧」；旧路径标 `deprecated` + 失效日期；止损线触发即回滚。对方发来的通知在开工时扫 `.agent/inbox/`，同 id 只执行一次，处理完移出。判据：通告/回执各一份、拆除有日期、C18 未处理计数为 0。
17. **调研留档**：联网调研必落 `research/<date>-<slug>.md`（问题 / 结论 / 来源 + 访问日期 / 采纳与不采纳）；下游笔记只引用不复制。判据：C19。

## 4. 标准流程（KB / Dev 通用骨架）

1. **读**：`AGENTS.md` → `BRIEF`/任务 → 对应分册（只读一节）。
2. **盘点**：列文件与已知问题；分确定项 / 判断项 / 安全项。
3. **计划**：一句话说明改什么、怎么验；修 bug 先复现。
4. **改**：一次一个主题；确定项直接修；判断项先确认真源；安全项按硬规矩 14 分档处置。
5. **验**：跑项目自带命令；记录命令 + 退出码；查不了写 `unverified`。
6. **交接**：更新 `HANDOFF`（现状/下一步/不能做/怎么验）；不堆历史。
7. **报告**：结论 1 行 → 证据（文件:行/命令）→ 改动 → 未验证/风险。

## 5. 完成闸门（5 条）

- [ ] 改动已落盘，`report.json` 已写；格式见 `assets/AGENTS.template.md` 的最小示例（`found` 是对象数组，带 `id`）。
- [ ] 验证命令 + 退出码在 `report.json.verification`。
- [ ] 交接已更新，且只读它能答四问：在哪 / 下一步 / 怎么验 / 不能做什么。
- [ ] 没碰禁区文件；没复制敏感值；没做未批准的删除。
- [ ] 报告四段齐全。

## 6. doctor（只读体检）

```bash
# 在 skill 目录运行；或在任意目录用完整路径
python <skill>/scripts/agent_doctor.py --root <项目根> [--vault-root <解析根>] [--peers <节点清单>] [--todo <文件>]
python <skill>/scripts/agent_doctor.py --self-test
python <skill>/scripts/peers_matrix.py <root1> <root2> ...   # 跨节点矩阵，只读
```

- MVP 10 项：C1 token / C3 标题 / C5 链接 / C6 计数 / C10 敏感（含裸 token 前缀）/ C15 全局副本 / C16 安全边界 / C17 项目级轮子 / C18 多节点边界 / C19 调研归档。
- 只报不改；WARN/UNVERIFIED 写 `todo.md` 交人。
- 有 FAIL 先修；`--strict` 把 WARN 也当失败。

## 7. 全局 vs 项目（容易放错）

| 放全局 | 放项目 |
| --- | --- |
| 沟通风格、改动边界、安全底线、何时停 | 命令、目录结构、团队约定、验收标准 |
| 跨项目不变的行为 | 只在某仓成立的事实 |

全局模板：`assets/GLOBAL-AGENTS.template.md`。两份安装文件带同一版本头，用 C15 校验。

## 8. 不做什么

- 不为一次性任务建抽象层/配置系统。
- 不把教材/PPT/聊天截图放进可公开的库。
- 不用「跑过了」代替「跑出了什么」。
- 不把没验证的判断写成规矩；不确定就标「（推断）」/「待确认」。

## 9. 指路

| 需要 | 读 |
| --- | --- |
| 12 条原则 + 反例 | `references/principles.md` |
| 五类骨架、闸门、腐化点 | `references/archetypes.md` |
| 7 层维护、三态、三查、GC | `references/maintenance.md` |
| 预算/快照/写入闸门/去重 | `references/memory.md` |
| 写作口吻/低损编辑 | `references/writing.md` |
| 写作风格页 / 轮子清单模板 | `assets/{WRITING-STYLE,WHEEL-MANIFEST}.template.*` |
| 模板 | `assets/{AGENTS,HANDOFF,GLOBAL-AGENTS}.template.md` |
| 找现成轮子（工具/skill/库） | `references/wheels.md` |
| 跨仓/外部写入/第三方 agent/分发副本 | `references/multi-repo.md` |
| 调研归档、给别的库出笔记 | `references/multi-repo.md` §7 + `assets/RESEARCH.template.md` |
| 体检 | `scripts/agent_doctor.py` |
