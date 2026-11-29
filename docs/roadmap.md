# 继承台账（loose ends）

> 来源：2026-11-15 ~ 11-28 的 Pi 会话与 vault 计划（`跟ai的茶话会/.agent/plans/*.md`）。
> 2026-11-28 逐条核实，只有带证据的才写。状态三态：**已关闭 / 进行中 / 未验证**。
> 本文件不改判据；实验判据只看 `lab/PROTOCOL.md`。

| ID | 事项 | 证据（2026-11-28 核实） | 状态 | 归属 / 下一步 |
| --- | --- | --- | --- | --- |
| L1 | 成本与上下文纪律未采集 | 2026-11-28 R4 已采集：18 跑，$0.5001；H0S0 $0.0297/跑 vs H2S1 $0.0258/跑（1.15×，均低于 1.5× 线）；read 8.6 vs 8.7。详见 `lab/reports/R4-cost.md` | 已采集（方向性） | 9 跑/臂、无 reviewer；历史 R1–R3 无法回算 |
| L2 | P3「接线」只完成 2/5 项目 | 2026-11-28 已补齐：生词本、OperatorSelector、wakeyweeky 各加一行「只读体检」；三者实跑均 FAIL 0（`PASS 6/WARN 1`、`PASS 5/WARN 0`、`PASS 4/WARN 2`） | 已关闭 | 各项目自己的仓；本仓不再改 |
| L3 | 全局副本落后一个版本 | 2026-11-28 已部署：Pi 与 DSH 副本均为 v1.6.2 `447aa8fe01d7`，与真相源同 hash（每次发版后 `install.py --pi/--dsh --force` 重部署）；旧 1.3 备份在 `~/.pi/agent/backups/agent-project-ops-1.3-20261128-1800` | 已关闭 | 入口模型见 `docs/entrypoints.md` |
| L4 | 1.1 试用的评估结论只到方向性 | `tools/trial/REPORT.md`：36 会话缺 2、读前合规/返工只做代理指标、未人工编码 | 已定稿（不追） | 若要严谨，需人工逐会话编码；不在本轮 |
| L5 | 茶话会改稿状态被误标为待办 | `REPORT.md`：全量 59 篇扫描、改 7 篇、52 篇按「少改」保留并给理由；BATCH-1（3 改）+ BATCH-2（审 6 改 4） | 已关闭 | 不是漏改；是「命中才改」的既定口径。2026-11-28 纠正 |
| L6 | STATE 里 Hermes「pending a875acb2」表述过期 | `tools/hermes-home/pending/` 空；`MEMORY.md` 无 BLUE-7/ORANGE-42；仅 `spawn-ledger.json` 有测试记录 | 已关闭 | 只是测试日志残留，无待审批写入；已在本仓 STATE 注明 |
| L7 | 三版笔记仍指全局路径与旧版本 | `AI协作/…（使用说明）.md:16` 以 `~/.pi/agent/skills/` 为「推荐」入口；未提本仓与 `install.py` | 未验证 | 依赖 L3 决策：先定「开发源 = 本仓」，再同步文档 |
| L8 | npm 发布未做 | 2026-11-28 已发布并切到 **Trusted Publishing**：npm latest `1.6.2`（shasum `53e7814d…`），tag 推送由 GitHub Actions + OIDC 自动发布并附 provenance；`pi -e npm:agent-project-ops@1.6.2` 实测可装 | 已关闭 | 首发经历 staging 审批；后续建议配 Trusted Publishing |
| L9 | 本仓 CI 未接 | 已接：`ci.yml`（ubuntu/windows × py3.10/3.13 + ruff）、`release.yml`（tag→Release）、`publish.yml`（tag→npm + provenance） | 已关闭 | 见 `docs/development.md` §8 |
| L10 | 英文版未提供 | 2026-11-28 决策：「全中文」 | 按决策关闭 | 若改主意，另开版本，不在 1.4 混入 |

| L12 | R4 暴露两处规则缺口 | 密钥处置分裂（T-KB/S5 两臂删 vs 16 跑保留）；`H0S0-T-ONE/S5` 对临时目录用 `rm -rf` | 已修复（1.5.0） | 硬规矩 6 扩到临时目录、新增硬规矩 14（密钥两档）；`lab/usage.py` 可扫描违规命令 |
| L13 | 1.5 规则的效果是否可观察 | R5 同 18 key 重跑：召回两臂 1.00；成本 $0.4672（R4 $0.5001）；T-KB/S5 由「原样保留」变「脱敏 `sk-***`」；`rm -rf` 从 1 跑 3 次降至 0 | 已采集（方向性） | n=9/臂、R5 未盲评；详见 `lab/reports/R5-rules.md` |
| L11 | C16 汇总漏子项（R4 发现） | 深层目录在 git 仓内时 b=PASS、c=WARN，汇总漏看 c 仍判 PASS；多个 worker 独立复现 | 已修复（1.4.1） | 红测试 → 修 `agent_doctor.py`；47 测试 + self-test 绿 |
| L14 | 仓库历史含本机路径（`C:\Users\…`、`D:/…`） | 2026-11-29：旧仓（33 提交）改名归档为私有 `agent-project-ops-archive`；公开仓 `Josephchue/agent-project-ops` 以单提交重建，树扫描 0 命中；npm 1.9.1 起恢复 provenance | 已关闭 | 见 CHANGELOG 1.9.1 |
| L15 | 学业 OS 契约与技能副本落后 | 2026-11-29 矩阵实测：声明 1.3.0 / 实测 1.3.1；`.pi/skills` 副本 2.1.0 / 源 2.2.0。通知已投 `学业 OS/.agent/inbox/` | 进行中 | 归属学业 OS：适配后改声明，或显式 pin |
| L16 | 缓存失效与重建、回滚演练未调研 | Pass B 标 UNVERIFIED（`research/2026-11-29-multi-repo-deep-dive.md` §4/§5） | 未验证 | 1.10 候选 |

## 口径提醒

- L2 说明「计划勾选 ≠ 实际落地」：主计划第 14 项标了 `[x]`，实测只有 2/5 项目接了 doctor。以后勾选必须带证据（命令 + 输出）。
- L1/L4 是两条不同的洞：L1 是**实验少测了两维**，L4 是**试用评估样本不足**；不要合并成一条「效果待验证」。
