# 入口模型：一个真相源，多处运行入口

> 一句话：**只在本仓改；别处都是副本。** 本仓是唯一开发入口，不是唯一的运行副本。

## 1. 一个真相源，四种角色

| 位置 | 角色 | 谁改 | 怎么更新 |
| --- | --- | --- | --- |
| `skills/agent-project-ops/`（本仓） | **唯一真相源** | 人 / agent 在本仓改 | 每次改动 |
| `.pi/skills/agent-project-ops`（junction） | 本仓内的运行入口（实时） | 不手改 | `python scripts/install.py --scope project --link`，建一次 |
| `~/.pi/agent/skills/agent-project-ops`（副本） | 其他项目的运行入口（快照） | 不手改 | `python scripts/install.py --pi --force`，发版或重要修复后 |
| `~/.dsh/skills/agent-project-ops`（副本，DSH） | DSH 用户的运行入口（快照） | 不手改 | `python scripts/install.py --dsh --force` |
| `~/.hermes/skills/agent-project-ops`（副本，Hermes） | Hermes 的运行入口（快照，**可由 runtime 改写**） | 不手改 | `python scripts/install.py --hermes --force` |

```text
本仓 skills/agent-project-ops        ← 唯一改这里
        │
        ├── junction → .pi/skills/…   ← 在本仓开会话时加载（跟随改动）
        ├── copy    → ~/.pi/agent/skills/…     ← 在其他项目开会话时加载（需部署）
        ├── copy    → ~/.dsh/skills/…         ← DSH
        └── copy    → ~/.hermes/skills/…      ← Hermes（curator 可能改它）
```

## 2. 为什么全局是副本，不是链接

- 链接会让**未完成/未提交的改动**立刻进入所有项目；副本只在你部署时换版本。
- 副本是快照：落后是常态，不是故障。`scripts/status.py` 会显示 `same` / `DIFF`。
- 真正的风险不是「副本存在」，而是「改了副本却不改真相源」。所以规则只有一条：**不要在副本里改任何东西**。

## 3. 部署（更新全局）

```bash
python -m unittest discover -s tests      # 先绿
python scripts/check.py                   # FAIL 0
python scripts/install.py --pi --force    # 旧副本改名为 .bak-<时间戳>，不删除
python scripts/install.py --dsh --force
python scripts/install.py --hermes --force
python scripts/status.py                  # 三处副本都应显示 same
```

`--force` 不做递归删除：旧目录改名为 `skills.backups/agent-project-ops.bak-<YYYYmmdd-HHMMSS>`（放在 skills 目录**之外**，避免被当成第二个同名 skill）。

## 4. 回滚

```bash
# 备份位置（本次 1.3 → 1.4.0 的备份）
~/.pi/agent/backups/agent-project-ops-1.3-20261128-1800

# 最小回滚：把备份移回 skills/，先移走当前副本
```

## 5. 同名时的加载行为

Pi 对同名 skill 保留先发现的那个并告警。本仓同时存在项目级 junction 与全局副本（同名、同内容）时，实测只加载项目路径、无告警（`pi -p` 启动检查，2026-11-28）。**不要把「没告警」当成可依赖的契约**：保持两处版本一致，就不会碰上这个边界。

## 6. 本仓验证口径

| 检查 | 看什么 | 不看什么 |
| --- | --- | --- |
| `scripts/check.py` | 本仓版本三联、结构、doctor 自测 | 全局副本是否落后 |
| `scripts/status.py` | 本仓 + 项目 junction + 全局副本的版本与 hash | 副本内容是否正确（只比 hash） |
| `tests/` | doctor 判定、脚本行为、夹具契约 | 部署状态 |

> Hermes 副本是唯一可能被 runtime 自己改的入口（curator）。看 `status.py` 的 `DIFF` 或 doctor `C18`（`kind: "dist"` 比版本 + sha256），不要只看版本号。

## 7. 开源后的分发

- `pi install npm:agent-project-ops@X.Y.Z`（首选）或 `pi install git:github.com/Josephchue/agent-project-ops@vX.Y.Z` → 装的是发布快照，不连开发仓。
- 本仓的 `skills/` 布局与安装器不依赖这台机器，别人克隆后 `python scripts/install.py` 即可。
