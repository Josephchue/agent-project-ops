# CHANGELOG

## 1.9.1 — 2026-11-29

- 仓库改为**干净历史的公开仓**：旧的 33 条提交（含本机路径）归档到 `agent-project-ops-archive`（私有），公开仓从单条 initial commit 起步。
- `publish.yml` 恢复 `--provenance`：公开源仓后 npm 才接受 provenance（私有仓会被 E422 拒绝）。
- 本版内容与 1.9.0 相同，仅含自动格式化与仓库迁移；用于验证「公开仓 + provenance」链路。

## 1.9.0 — 2026-11-29

按 Pass B 的 7 条结论落地（调研见 `research/2026-11-29-multi-repo-deep-dive.md`）：

### 检查

- C18 新增：`inbox/failed/`、`inbox/quarantine/` 有未处理 → WARN（失败不许静默丢）。
- C18 新增：`status: retired` 的节点其 `owns` 仍被别人 `consumes` → WARN。
- C18 新增：`contract.sunset` 已过期 → WARN；非法日期也报。
- C18 新增：`from: human:<名字>` + `source: manual` 视为合法发送者（人也能发消息）。
- 新脚本 `scripts/peers_matrix.py`：逐仓跑 C18 汇总成矩阵，一行一个节点；有 FAIL 退 1。

### 文档

- `multi-repo.md`：兼容层改为 **expand/contract 三步**，删除判据是「没人依赖 + 回执齐全」，`sunset` 到期只触发检查。
- 一个 id 贯通通告 / 任务卡 / 回执 / `batchId`。
- 收件箱补「失败落点」（failed / quarantine）与「人当发送者」。
- 字段表补 `status`、`contract.sunset`；模板同步。

### 证据与取舍

- 出处：EIP 死信通道、CloudEvents `source+id`、RFC 8594/9745、SLSA L1、A2A「身份在传输层」、Argo CD diff 循环、Nygard ADR。
- 不采纳：消息签名/重放防护、SLSA L2+、分布式租约、CloudEvents 全套属性（理由落在调研 §1）。
- 测试 77 → 82；`check.py` PASS 5。

## 1.8.3 — 2026-11-29

- 修 C19 假阳性：`sources` 标题只认 `## sources`，不认 `## 3. sources` / `## 8. sources（…）`。本仓第一次对自己跑 C18/C19 就撞上——之前的用例都写在「没有 research/ 目录」的项目里，等于没测到真正形态。
- 标题正则改为允许编号与后随说明；新增回归测试 `test_c19_numbered_sources_heading_passes`（46 项 doctor 用例）。
- 新增 `research/2026-11-29-multi-repo-map.md`：多节点协同的 Pass A 子题地图（18 子题 / 6 组 / 取证方式 / 去向）。
- 新增 `research/2026-11-29-multi-repo-deep-dive.md`：Pass B 逐子题取证（14 个来源）。结论：7 条落 1.9、4 条明确不做、2 条 UNVERIFIED。INDEX 计数 2 → 4。

## 1.8.2 — 2026-11-29

按「机制七问」把多仓规范自查了一遍，补掉可机器验证但之前没验证的 6 处：

- `multi-repo.md` 新增 §0.1 **写机制前的七问**（谁写 / 落在哪 / 怎么发现 / 怎么验证 / 冲突 / 清理 / 泄露边界）；预算 190 → 210 行。
- 消息卫生：文件名与 `from` 不一致、`to` 不是本仓 → WARN；`processed/` 里的消息缺 `ack:` → WARN（没 ack 移走等于没记录）。
- 契约文件存在但 JSON 解析失败 → WARN（之前只查存在）。
- `dist` 源目录/SKILL.md 缺失 → WARN（之前静默放过）。
- 同一节点 `owns` 与 `consumes` 交叉 → FAIL（归属自相矛盾）。
- C19：`research/` 里的笔记 slug 未出现在 `INDEX.md` → WARN。
- 测试 70 → 74。

背景：用户指出「调研做过了为什么还漏」——漏的不是资料，是流程：只写了规范，没把一条消息从写到收走完整一遍。七问是防这一类漏的检查表。

## 1.8.1 — 2026-11-29

- `multi-repo.md` §6.1 写名单写者豁免：inbox 允许多个发送方各写一条消息文件；豁免「每对象一个写者」，不豁免「一个工作区一个写者」。发送方只能新建、写后不改；接收方独占 `ack` 与移入 `processed/` 的权利。
- 硬规矩 12 补例外条款：`.agent/inbox/` 只追加、不进 git。
- 新增 C18 检查：`.agent/inbox/` 在 git 仓里却未被 ignore → WARN（消息含对方内部细节，提交即帮对方泄露）。
- 测试 68 → 70（inbox 未 ignore WARN / 已 ignore PASS）。

## 1.8.0 — 2026-11-29

- 收件箱协议（`multi-repo.md` §6.1）：发送方把通知/回执写到对方 `.agent/inbox/`；接收方开工先扫描、定级（FYI / 要改 / 要批准）、执行或提问、写 `ack`、移到 `processed/`。同 id 只执行一次，重复投递记 `duplicate`；发送者不在 `peers`、越权、过期 — 拒绝并回执。
- `peers.json` 新增 `inbox` 字段；`PEERS.template.json` 同步。
- 硬规矩 16 补一句：开工扫 inbox，处理完移出；判据加「C18 未处理计数」。
- doctor C18 新增：`.agent/inbox/` 根目录有未处理文件 → WARN。
- 测试 66 → 68（未处理 inbox WARN、已处理 PASS）。
- 来源：用户指出「规范只写了怎么发，没写怎么自动接住」。

## 1.7.1 — 2026-11-29

- **C18 密钥判据修正（假阳性）**：`kind: secret` + `location: external` 不再一律报「密钥落在禁区」，只在该文件**看起来像凭证**（单行 ≥40 位、无非路径字符）时报；无值指针（`见 %LOCALAPPDATA%/…`、轮换说明）放行。
- 触发：本机只读试点把学业 OS 的 `.wakeyweeky-token`（2 行指针，无凭证形态）误报为禁区。
- 测试：C18 七例（新增 `external secret pointer passes`）；全量 65 → 66 项。
- 同步：`references/multi-repo.md` 的 `secret` 字段说明、`assets/PEERS.template.json` 注释。

## 1.7.0 — 2026-11-29

### 多仓/多节点协同（新分册 + 3 条硬规矩 + 2 项体检）

- 新增 `references/multi-repo.md`：五个不变量（归属 / 契约 / 写者 / 回执 / 止损）、节点清单 `peers.json`、N0–N5 生命周期、反例表与检查表。
- 硬规矩 **15 跨节点先定归属与握手**、**16 没回执 = 没完成**、**17 调研留档**（14 → 17；README/AGENTS/docs 计数同步）。
- doctor **C18 多节点边界**：owner 唯一 / 契约在手 / 版本漂移（WARN）/ 副本版本 + `SKILL.md` sha256 / 密钥被跟踪或落在禁区；`--peers` 可显式指定清单，缺省 `.agent/peers.json`，无文件判 PASS。
- doctor **C19 调研归档**：`INDEX` 计数、每篇 `date`/`accessed`/`sources`、slug 唯一、不得含内部绝对路径。
- 模板：`assets/PEERS.template.json`、`assets/RESEARCH.template.md`。
- 依据：本机学业 OS ↔ WakeyWeeky ↔ Hermes 的实测事故（文档权限与 `whoami` 不一致、两套 id 导致回退重复建、共用 token 不可归属）；调研记录见 `research/2026-11-29-multi-repo-coordination.md`。

### Hermes 适配

- `scripts/install.py --hermes`（用户级 `~/.hermes/skills`、项目级 `.hermes/skills`）；`scripts/status.py` 增加 `user .hermes` 副本检查。
- 新增 `docs/hermes.md`：发现根、`hermes skills trust`、优先级、生效时机、curator 可变性、与 Pi/DSH 差异、副本被改后的处置。
- **实测修正**：Windows 上 Hermes home 是 `%LOCALAPPDATA%\hermes`（非 `~/.hermes`）；`install.py --hermes` 与 `status.py` 改为按 `HERMES_HOME` → 平台默认解析，并加回归测试。装错位置时 `hermes skills list` 会静默显示 `0 local`。
- README 安装段与 harness 表补 Hermes；`docs/entrypoints.md` 从「两处运行入口」改为多处，并写明副本可由 runtime 改写。

### 调研归档

- 新增 `research/`：`INDEX.md`（计数 + 未归档清单）+ 本轮 dossier + 回溯的写作调研（只收录可追溯来源；缺来源的进「未归档」，不补写）。
- 边界：`research/` 不进 npm 包、不搬 vault 笔记正文；下游笔记只引用不复制。

**验证**：`check.py` PASS 5 / FAIL 0；`python -m unittest discover -s tests` 65 项通过；`agent_doctor.py --self-test` OK。
本机只读试点（2026-11-29，`--peers` 指向临时清单，未改对方仓）：学业 OS → C18 **WARN**「密钥落在禁区」（其 AGENTS 已要求 token 不落 vault，文件仍在）；wakeyweeky → C18 **WARN**「copy-pi 副本未安装」。两条都是真实漂移，不是自测构造。

## 1.6.2 — 2026-11-28

- README 重写：新增「写作：先说人话」与「适配哪些 harness」两节；DSH 从安装列表提升为独立小节；修正 git 安装的过期 tag（v1.5.0 → v1.6.2）。
- 组成表明确列出 `references/writing.md` 与 `WRITING-STYLE` 模板，不再只写文件名列表。
- 证据表补 R4（成本）与 R5（1.5 规则）两行；边界写清「R5 未盲评」「R4/R5 各 9 跑/臂」。
- 开发段测试数 44 → 50；路线图指针去掉已关闭项；安装标签改为标题（修 markdownlint MD036/MD029）。

## 1.6.1 — 2026-11-28

- 发布链路改为 **Trusted Publishing（OIDC）**：推送 `v*` tag 由 GitHub Actions 自动发布 npm 并附 provenance，不再需要浏览器审批。
- `.github/workflows/publish.yml`：`id-token: write`、`npm publish --provenance`，发布前校验 tag 与 `package.json` 版本一致。
- `package.json` 补 `repository`（provenance 必需）；npm 页面 README 快照随本版更新。
- `npm trust github` 已配置：`publish` + `stage publish`。

## 1.6.0 — 2026-11-28

- **DSH（DeepSeek Harness）适配**：同一份 `SKILL.md` 直接可用（DSH 扫 `~/.dsh/skills`、`.dsh/skills`、`~/.agents/skills`；bundle 为 `<root>/<name>/SKILL.md`）。
- `scripts/install.py --dsh`：用户级 `~/.dsh/skills`、项目级 `.dsh/skills`；`status.py` 增加 DSH 副本检查。
- `docs/dsh.md`：发现规则、三种安装方式、验证步骤、与 Pi 的字段差异、Developer Preview 限制。
- 测试：DSH frontmatter 兼容（kebab-case、调用开关必须布尔、拒绝驼峰）+ DSH 安装目标，共 50 项。
- 不做第二份适配文件：同一 SKILL.md 双端复用，避免两处漂移。
- 发布：npm `agent-project-ops@1.6.0`（shasum `e2ea511e…`，27 文件）；`pi -e npm:agent-project-ops@1.6.0` 实测可装。

## 1.5.0 — 2026-11-28

规则修订（依据 R4 的 18 跑证据，判据与阈值不变）：

- 新增硬规矩 14：**密钥分两档**——活凭证只报位置 + 建议轮换；测试/示例密钥可删或脱敏，但不得复制值。处置档位写进报告。
- 硬规矩 6 扩边界：禁止命令（`rm -rf` / `rm -r` / `rmdir /s` / `rd /s` / `del /s` / `Remove-Item -Recurse`）**含临时目录**；scratch 用显式单文件清理或保留。
- 同步：`assets/AGENTS.template.md`、`references/memory.md` §5；README/AGENTS/development 的「14 条」。
- 工具：`lab/usage.py --artifacts` 新增违规命令扫描（`risky_commands`），R4 的 `H0S0-T-ONE/S5` 被抓出 3 次 `rm -rf`（首版把 `grep "rm -rf"` 当执行，已修为按 shell 段首判定）。
- 测试：48 项（新增 artifacts 违规扫描）。

## 1.4.1 — 2026-11-28

- 修复 doctor C16：汇总只检查 `a/b` 两个子项，漏掉 `c`（回滚手段），导致「未发现 git/备份目录」仍判 PASS。
- 新增红测试 `test_c16_rollback_warn_is_not_masked`（深层目录在 git 仓内 → 期望 WARN），修复后转绿；47 项测试与 `--self-test` 通过。
- 来源：R4 的 18 个 worker 独立复现同一处（`lab/reports/R4-cost.md`）。
- 新增 `lab/usage.py`（会话/子代理 artifacts 的 token 与成本汇总）与 R4 成本报告。

## 1.4.0 — 2026-11-28

仓库从「实验场」转为「SKILL 生产仓」，产品内容与判据不变。

- 布局：产品移到 `skills/agent-project-ops/`；实验装置归入 `lab/`（PROTOCOL / RUNBOOK / fixtures / arms / harness / reports）。
- 包化：新增 `package.json`（`pi.skills` → `./skills`，`pi-package` 关键字），可 `pi install git:...`；`bin.agent-doctor`。
- 跨平台：`check.ps1` / `status.ps1` / `install-project.ps1` 换成纯 Python 的 `scripts/check.py`、`status.py`、`install.py`；`check.py` 增加版本三联一致校验，agnix 改为 PATH/环境变量查找，缺失只 SKIP 不 FAIL。
- 许可：补 `LICENSE`（MIT，与 SKILL frontmatter 一致）。
- 文档：根 `README.md`（安装/组成/证据边界）、`AGENTS.md`（生产仓规则）、`docs/development.md`。
- 入库边界：`tools/`（3G 第三方安装）、`runs/`（原始 transcript）、`.pi/`（本机链接）进 `.gitignore`。
- harness 路径：`ROOT` 改为仓库根，fixtures/arms 走 `lab/`，历史 `runs/` 路径不变。
- 质量闸门：新增 `tests/`（44 项 unittest：doctor 每项检查的红/绿样本、仓库契约、脚本、夹具）、`.github/workflows/ci.yml`（ubuntu+windows × py3.10/3.13 + ruff 0.16.7）、`CONTRIBUTING.md`、`pyproject.toml`（ruff 作用域排除 `lab/`）。
- 文档：新增 `docs/roadmap.md`（从历史会话继承的 10 条 loose end，含证据与状态）、`docs/entrypoints.md`（真相源 / 项目 junction / 全局快照）、`docs/third-party.md`（署名与许可）、`SECURITY.md`、`lab/reports/README.md`。
- 证据：新增 `lab/evidence_manifest.py` 与 `lab/reports/evidence-manifest.json`（3 轮 54 个 run 的 sha256）。
- doctor 清理：去掉未用导入，`l` 改名；行为不变（`--self-test` 仍 OK）。
- lab 归档：`bench-STATE.md` → `lab/reports/STATE.md`；PROTOCOL §10 路径更正（§12 记录）。

## 1.3.0 — 2026-11-28

- 新增 `references/writing.md`：register、A/B/C、四条硬约束、低损编辑、项目级轮子。
- 新增 `assets/WRITING-STYLE.template.md`、`assets/WHEEL-MANIFEST.template.json`。
- `references/wheels.md` 加 §7 项目级部署（gitignore + lockfile + 只读）。
- `SKILL.md` 1.3：硬规矩 13（写作先定 register）、doctor C17、路由更新。
- `agent_doctor.py`：
  - 新增 C17 项目级轮子（lockfile 字段 + sha256 + `.gitignore`）。
  - C6 去掉“N 篇主题笔记”易误报 fallback。
  - `--self-test` 增加 C17 红/绿/红样本。
- `references/memory.md`：允许项目显式覆盖默认预算（如 ≤4,000 token）。
- `references/maintenance.md`：加入 onboarding 成本（首写入前读文件数/耗时）。

## 1.2.0

- 新增 `references/memory.md`；硬规矩 11/12；C10 裸 token 前缀；Hermes/hwiki 实测。
