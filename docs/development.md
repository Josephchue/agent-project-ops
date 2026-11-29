# 开发与维护

> 面向改这个 skill 的人。产品判定规则在 `skills/agent-project-ops/SKILL.md`；本文件只讲怎么改、怎么验、怎么发。

## 1. 单一事实源

| 事实 | 唯一落盘位置 | 其他位置 |
| --- | --- | --- |
| 版本号 | `VERSION` | `package.json`、`SKILL.md` 的 `metadata.version`、`CHANGELOG.md` 首条（由 `check.py` 校验一致） |
| 路由与 17 条硬规矩 | `skills/agent-project-ops/SKILL.md` | `README.md` 只做摘要 |
| 检查项语义 | `SKILL.md` §6 + `scripts/agent_doctor.py` | 不自建第二份清单 |
| 实验判据 | `lab/PROTOCOL.md` | 只追加 §12 / §13，不改正文 |
| 历史结论 | `lab/reports/` | `README.md` 只引用数字 |

## 2. 开发循环

```bash
cd <repo>
python scripts/check.py        # 基线必须全绿
python scripts/status.py       # 版本 / hash / 链接
python -m unittest discover -s tests
# 改 skills/agent-project-ops/...
python -m unittest discover -s tests
python scripts/check.py        # 再验一次
```

然后在 Pi 里 `/reload`，确认 `/skill:agent-project-ops` 的 scope 与路径符合预期。

## 3. 本地加载（trust 与替代方案）

- 项目级加载需要一次 `/trust`（只对该项目生效），之后 `/reload`。
- 没有 trust 或不想改项目配置时，用显式加载，不碰全局：

```bash
pi --no-skills --skill ./skills/agent-project-ops
```

- 需要给别的项目用时，走安装器，不要手工改全局目录（三处位置的角色见 `docs/entrypoints.md`）：

```bash
python scripts/install.py --scope project --link   # 项目级
python scripts/install.py                          # 用户级 ~/.agents/skills
```

## 4. 改判定逻辑（doctor）

1. **先补红样本**：在 `agent_doctor.py --self-test` 里加一个必须 FAIL 的坏样本。
2. 确认红：`python skills/agent-project-ops/scripts/agent_doctor.py --self-test` 按预期失败。
3. 再改判定，让红转绿、原本的绿不变。
4. 同步 `SKILL.md` §6 的检查项列表与 `README.md` 的 10 项表格。

不许先改绿再补红——那等于没有判据。

## 5. 版本与发布

1. 改 `VERSION`、`package.json`、`SKILL.md` 的 `metadata.version` 三处（`check.py` 会拦不一致）。
2. `CHANGELOG.md` 顶部加一节：版本 + 日期 + 改动 + 证据。
3. `python scripts/check.py` 全绿。
4. 提交并打 tag，例如 `v1.4.0`。
5. 发布说明只写可复核的：命令、退出码、数字来源。
6. 发 npm 后，Pi 的 `npm install` 可能命中旧 packument（`notarget`）：先跑一次 `npm install <包名>@<版本> --prefer-online` 刷新缓存，再 `pi -e` 验证。

已在别人机器上装过的副本，用 `python scripts/install.py --force` 更新；它会把旧目录改名为 `agent-project-ops.bak-<时间戳>`，不删除。

## 6. 实验装置（lab/）

`lab/` 是历史证据与可复跑装置，不是产品：

```bash
python lab/make_fixtures.py --force          # 只在改过生成器时（会覆盖夹具，先确认）
python lab/make_arms.py --base lab/arms/D --out lab/arms/R2
python lab/prepare_round.py --round R4 --arms H0S0,H2S1 --seeds S1,S2
python lab/score_round.py --round R4
```

`runs/` 是原始产物目录（不入库，含 transcript）。跑新实验前读 `lab/RUNBOOK.md`，判据改动只允许追加到 `lab/PROTOCOL.md` 的变更记录。

## 7. 提交前检查表

- [ ] `python -m unittest discover -s tests` → OK
- [ ] `python scripts/check.py` → `FAIL 0`
- [ ] `ruff check .` 无报错（装了 ruff 才跑；CI 用 0.16.7）
- [ ] `python scripts/status.py` → 项目链接 OK（若存在）
- [ ] 没有把 `tools/`、`runs/`、`.pi/` 加进暂存区（`git status` 复核）
- [ ] 没有密钥、真实名单、内部绝对路径进入 diff
- [ ] `CHANGELOG.md` 与版本一致

## 8. CI

`.github/workflows/ci.yml` 跑三件事：

| job | 内容 | 失败含义 |
| --- | --- | --- |
| test | ubuntu + windows × Python 3.10/3.13：`unittest` + `check.py --skip-agnix` | 代码或契约破了 |
| lint | `ruff check .`（0.16.7） | 风格/未用导入 |

agnix 不在 CI 安装：缺失时 `check.py` 记 SKIP，本地有则自动跑。

> 注意：CI 只验证本仓，不替代 `lab/` 的实验复跑；实验判据仍以 `lab/PROTOCOL.md` 为准。
