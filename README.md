# agent-project-ops

> 给长期运行的 agent 项目一套**可判定**的规范骨架，外加一个只读体检器。
> 同一份 `SKILL.md` 用在 Pi、DSH、Hermes：先判项目类型，只读对应那一页，按 17 条硬规矩干活，最后跑 `doctor`。

适用：知识库（Obsidian/笔记）、带外部写入的控制台、开发仓、一次性交付（作业/PPT/pre）、团队仓。

## 它解决什么

| 反复出现的症状 | 本 skill 的处置 | 判据 |
| --- | --- | --- |
| 规则写了没人执行，`AGENTS.md` 越写越长 | 常驻层按 token 预算；超预算必须拆 | doctor C1 |
| 交接过期，按 `HANDOFF` 做直接做错 | 交接四问：在哪 / 下一步 / 怎么验 / 不能做什么 | 只读交接能答四问 |
| 数字手抄，报告和索引对不上 | 能算的算、能查的查；查不了写 `unverified` | 硬规矩 8 + 完成闸门 |
| 密钥进库、误删、越界改 | 分级自主；高风险写入先暂存再批准 | doctor C10 / C16 |
| 文档一股 AI 味，改稿越改越假 | 先定 register；A/B/C 分级；低损编辑 | 四条硬约束 + 项目级扫描器 |
| 两个仓各说各的，版本/权限对不上 | 节点清单 + 契约握手 + 变更列车 + 回执 | doctor C18 + 回执里的握手输出 |
| 调研做完就丢，笔记无法复用 | 一次调研一篇可溯源 dossier，下游只引用 | doctor C19 |

判定标准只有一条：规矩要能判。机器查不了、又没说清谁在什么时候看的，不写。

## 写作：先说人话，再谈风格

写作按五步走，不背「去 AI 味」词表：

1. 定 register：知识笔记、讲义、工作文档、作业，文体不同标准不同；不先定就不改。
2. A/B/C 分级：A 实测、B 共识、C 不要做；没有证据的写法不进 A。
3. 四条硬约束：信息守恒、不改强度、尊重文体与作者、少改。
4. 低损编辑：审稿、改稿、结构检查、信息守恒核对；不做整篇重写。
5. 项目级扫描器：工具放 `.agent/tools/`（gitignore），`tools.lock.json` 记 source/commit/sha256/license；只报告，不打分。

判据与模板：`references/writing.md`、`assets/WRITING-STYLE.template.md`、`assets/WHEEL-MANIFEST.template.json`。

边界：

- **不承诺「AI 检测率下降」**。外部研究复核 26 条流行判据，只有 11 条成立；剩余的多是伪相关。
- 我们的试点：茶话会 59 篇全量扫描，实际改 7 篇，52 篇按「少改」保留并给理由；7 篇的数字/URL 零漂移。
- 「读前合规 / 返工」只做了代理指标，**未人工逐会话编码** → 标记 UNVERIFIED，不当结论。

## 多仓 / 多节点协同

应用仓、控制台、第三方 agent runtime、分发的技能副本之间共享事实时，先在 `.agent/peers.json` 登记：每个节点独占什么（`owns`）、依赖什么、契约文件在哪、回执写到哪里。`doctor` 的 C18 会查归属是否重复、契约是否在手、版本是否漂移、副本有没有被改过、密钥是否落在仓内。

跨节点改动按「通告、兼容、适配、回执、拆旧」推进，旧路径标 `deprecated` 并写失效日期；异步写入走「提案、批准、任务卡、回执」，过期、编号模糊、目标不在白名单的一律拒绝。版本、端口和生效权限以运行时的 `ping`/`whoami` 为准，文档只作参考。

对方发来的通知投到 `.agent/inbox/`：开工先扫，同一个 id 只执行一次，处理完移到 `processed/`；失败进 `failed/`、坏消息进 `quarantine/`。跨节点时先跑 `peers_matrix.py` 看一遍全矩阵。

细则在 `references/multi-repo.md`，模板是 `assets/PEERS.template.json` 和 `assets/RESEARCH.template.md`。本仓的调研归档放在 `research/`，索引见 `research/INDEX.md`；下游笔记只引用，不复制正文。

## 安装

### A. Pi（npm，推荐）

```bash
pi install npm:agent-project-ops@1.9.1
```

### B. Pi（跟仓库 tag）

```bash
pi install git:github.com/Josephchue/agent-project-ops@v1.9.1
```

生产环境锁 tag/版本，不要用 `@main`。装完 `/reload`。

### C. DSH（DeepSeek Harness）

```bash
git clone --depth 1 https://github.com/Josephchue/agent-project-ops
cd agent-project-ops
python scripts/install.py --dsh        # → ~/.dsh/skills/agent-project-ops
```

同一份 `SKILL.md`，不维护第二个版本。DSH 的发现根、字段差异与验证步骤见 `docs/dsh.md`。

### D. Hermes（Nous Research）

```bash
git clone --depth 1 https://github.com/Josephchue/agent-project-ops
cd agent-project-ops
python scripts/install.py --hermes     # → <HERMES_HOME>/skills（Win: %LOCALAPPDATA%\hermes\skills）
```

项目级装法：`python scripts/install.py --scope project --hermes`，然后在项目里跑一次 `hermes skills trust`。
Hermes 全局只认 `$HERMES_HOME/skills`（Windows 为 `%LOCALAPPDATA%\hermes\skills`；不读 `~/.agents/skills`），且它的 curator 可以改本地技能——见 `docs/hermes.md`。

### E. 标准 skill 目录（Claude Code / Codex 等 `.agents` 布局）

```bash
python scripts/install.py                  # → ~/.agents/skills/agent-project-ops
python scripts/install.py --scope project  # → ./.agents/skills/agent-project-ops
python scripts/install.py --pi             # → ~/.pi/agent/skills/agent-project-ops
python scripts/install.py --link           # 符号链接，不复制（Windows 需开发者模式）
```

已存在会拒绝覆盖；确认要换用 `--force`（旧目录改名到 `skills.backups/`，不删除）。

### F. 只在本仓开发时加载，不动全局

```bash
pi --no-skills --skill ./skills/agent-project-ops
```

> 本仓是**唯一真相源**；`.pi/skills` 是本仓内的实时入口，`~/.pi/agent/skills` 与 `~/.dsh/skills` 是给其他项目用的快照。
> 只在真相源里改，部署与回滚见 `docs/entrypoints.md`。

## 适配哪些 harness

| harness | 安装方式 | 加载根 |
| --- | --- | --- |
| Pi | `pi install npm:agent-project-ops@1.8.3` | `~/.pi/agent/skills`、`.pi/skills` |
| DSH | `python scripts/install.py --dsh` | `~/.dsh/skills`、`.dsh/skills`、`~/.agents/skills` |
| Hermes | `python scripts/install.py --hermes`（项目级需 `hermes skills trust`） | `$HERMES_HOME/skills`、`.hermes/skills`、`.agents/skills` |
| Claude Code / Codex 等 | `python scripts/install.py` | `~/.agents/skills`、`.agents/skills` |

四者共用同一份 `SKILL.md`；差异只在加载路径、项目级信任与 frontmatter 的额外字段（DSH 对调用开关更严格，Hermes 可选 `metadata.hermes`）。

## 30 秒上手

1. 在项目根写最小 `AGENTS.md`（常驻层只放决策与红线，≤2k token）：

```markdown
# AGENTS.md
- 目标：<一句话>
- 可改范围：<目录>；禁区：<路径>
- 验证：<命令>
- 停：缺信息 / 删文件 / 越界 → 停下写进 unverified
```

1. 跑体检：

```bash
python <skill>/scripts/agent_doctor.py --root <项目根> --todo todo.md
python <skill>/scripts/agent_doctor.py --self-test   # 先证红再信绿
```

1. 有 FAIL 先修；WARN / UNVERIFIED 进 `todo.md`，交人裁决。

## 组成

| 路径 | 作用 |
| --- | --- |
| `SKILL.md` | 路由器：30 秒判定 + 四层文件模型 + 17 条硬规矩 + 完成闸门 |
| `references/writing.md` | 写作：register、A/B/C、四条硬约束、低损编辑、项目级扫描器 |
| `references/multi-repo.md` | 多节点：归属/契约/变更列车/回执/调研归档 |
| `references/` 其余 5 页 | archetypes / maintenance / memory / principles / wheels |
| `assets/WRITING-STYLE.template.md` | 项目风格页模板（口吻、术语、禁用句式） |
| `assets/PEERS.template.json` | 节点清单模板（repo / runtime / dist / secret） |
| `assets/RESEARCH.template.md` | 调研 dossier 模板（来源 + 访问日期 + 可引用片段） |
| `assets/` 其余 4 个 | AGENTS / HANDOFF / GLOBAL-AGENTS / WHEEL-MANIFEST |
| `scripts/agent_doctor.py` | 只读体检，纯标准库，跨平台 |
| `scripts/peers_matrix.py` | 跨节点矩阵：逐仓汇总 C18，一行一个节点 |
| `scripts/check.py` | 本仓自检：版本三联一致 / 结构 / 链接 / self-test / agnix |
| `scripts/install.py` | 跨平台安装（Pi / DSH / Hermes / `.agents`） |
| `scripts/status.py` | 版本、hash、Pi / DSH / Hermes 副本状态 |

`agent_doctor.py` 的 10 项检查：

| 项 | 查什么 |
| --- | --- |
| C1 | 常驻层 token 预算（≤2k；>5k 必须拆） |
| C3 | 粘连标题 / 重复标题 |
| C5 | 相对链接能否解析 |
| C6 | 索引声明计数与实际文件数 |
| C10 | 敏感文件名与内容（含裸 token 前缀） |
| C15 | 全局副本与项目副本版本头一致 |
| C16 | 安全边界（危险删除命令含临时目录、git 跟踪状态、回滚手段） |
| C17 | 项目级轮子 lockfile 的 sha256 与 `.gitignore` |
| C18 | 多节点边界（owner 唯一、契约在手、版本不漂、副本一致、密钥不在禁区） |
| C19 | 调研归档（INDEX 计数、来源 + 访问日期、slug 唯一、无内部绝对路径） |

三态输出：PASS / FAIL / UNVERIFIED。查不了不写通过。

## 证据与边界

来自 `lab/` 的对照实验（2026-11，详见 `lab/reports/`）：

| 轮 | 结论 |
| --- | --- |
| R1 | 载体×强制力 2×2：路由+doctor 的 D 臂 **98.1** > C 93.0 > A 90.4 > B 86.4 |
| R2 | 交接×安全 2×2：无交接 + 软安全 **95.5** 胜 |
| R3 | 三处交接 93.4 vs 基线 92.0，**差值在噪声内** |
| R4 | 成本首次可测：18 跑 **$0.5001**；两臂 1.15×，均低于 1.5× 线；read 8.6 vs 8.7 |
| R5 | 1.5 规则同题重跑：召回两臂 **1.00**；`rm -rf` 从 1 跑降到 0；T-KB/S5 由原样保留改为脱敏 |

诚实边界：

- 每臂 3–9 跑，**不作统计显著性声明**，只取方向性结论。
- 预注册阈值 **未全部达成**：召回 +15%（基线已接近 1.0，天花板）、交接四问 ≥80%（实测 0.75–0.80）。
- R4/R5 各 9 跑/臂；R5 未做独立盲评。
- 因此本 skill 的定位是「已验证有效的骨架 + 明确未验证的边界」，不是性能承诺。
- 原始 run 与 transcript 不随仓库发布；复核口径见 `lab/reports/README.md` 与 `lab/PROTOCOL.md`。

## 仓库结构

```text
.
├── skills/agent-project-ops/   # 产品
├── scripts/                    # 仓库级 check / install / status
├── tests/                      # 回归测试（doctor 红/绿样本、脚本、夹具契约）
├── docs/                       # 开发、入口模型、DSH、Hermes、署名、路线图
├── research/                   # 调研归档（一次一篇，索引 INDEX.md）
├── lab/                        # 实验装置：PROTOCOL、RUNBOOK、fixtures、arms、harness、reports
└── .github/workflows/          # CI + tag 触发 release / npm publish（OIDC）
```

## 开发

```bash
python -m unittest discover -s tests -v   # 65 项回归，约 36s
python scripts/check.py                   # 版本三联 / 结构 / doctor 自测
ruff check .                              # 可选；CI 会跑
```

开发循环、trust 与 `/reload` 说明见 `docs/development.md`；提交规则见 `CONTRIBUTING.md`；
未收口的项（评估样本不足、vault 侧文档同步、英文版）见 `docs/roadmap.md`。

## 许可证

MIT，见 `LICENSE`。第三方来源与许可（含「仅验证、不随仓」的工具）见 `docs/third-party.md`；
安全问题报告方式见 `SECURITY.md`。
