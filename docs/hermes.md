# Hermes（Nous Research）适配

> 结论：**同一份 `skills/agent-project-ops/SKILL.md` 在 Hermes、Pi、DSH 上都能用**，不需要维护第二个版本。
> 差别只在安装根、项目级信任，以及「Hermes 自己会改技能」这一条风险。

## 1. 依据

Hermes 自带文档 `~/.hermes/hermes-agent/website/docs/user-guide/features/skills.md`（本机 0.23.x 实读）：

| 项 | 事实 |
| --- | --- |
| 全局根 | `$HERMES_HOME/skills/`；Windows 默认 `%LOCALAPPDATA%\hermes\skills`，其他平台 `~/.hermes/skills` |
| 项目根 | `<repo>/.hermes/skills/` 或 `<repo>/.agents/skills/`（项目根 = 最近含 `.git` 的祖先） |
| 优先级 | project → local(`~/.hermes/skills`) → `skills.create_dir` → `skills.external_dirs` |
| 命名 | 名字 = 相对路径；支持分类子目录；重名时裸名会报 ambiguous，要用 `a/one` 这种前缀 |
| 信任 | 项目技能默认不加载，需 `hermes skills trust`（写 `skills.trusted_project_dirs`） |
| 激活 | 每个技能即斜杠命令（`/agent-project-ops`）；改动在下次 compaction 生效，`/reload-skills` 只刷新命令 |
| frontmatter | 兼容 agentskills.io；`name`/`description` 必填；`metadata.hermes`（条件、配置变量、平台过滤）可选 |
| 可变性 | **Hermes 可以自行修改/删除本地技能**；项目技能目录是仓的，curator 不动 |

我们的结构正好是 `<root>/agent-project-ops/SKILL.md`，frontmatter 只有 `name` / `description` / `license` / `metadata.version`——Hermes 直接可用。

## 2. 安装

**A. 用户级（所有项目都能用）**

```bash
python scripts/install.py --hermes
# Windows → %LOCALAPPDATA%\hermes\skills\agent-project-ops
# 其他   → ~/.hermes/skills/agent-project-ops
```

路径按 `HERMES_HOME` → 平台默认解析（本机实测：Windows 上 Hermes **不读** `~/.hermes`，装错位置时 `hermes skills list` 显示 `0 local`）。
默认的 `python scripts/install.py`（→ `~/.agents/skills`）全局也不被 Hermes 读取：全局根只有 Hermes home 下的 `skills/` 与 `skills.external_dirs`。

**B. 项目级（随仓库走）**

```bash
cd <你的项目>
python <本仓>/scripts/install.py --scope project --hermes
# → <项目>/.hermes/skills/agent-project-ops
hermes skills trust            # 只信任一次；写进 ~/.hermes/config.yaml
```

也可以装到 `<项目>/.agents/skills`（Hermes 与 Pi/DSH 共用）；两条路径都认，优先级 `project` 最高。

**C. 链接而不是复制（开发时用）**

```bash
python scripts/install.py --hermes --link
```

> 脚本**不会**替你改 Hermes 配置：`hermes skills trust` 是显式动作，需要你自己跑一次。

## 3. 验证

1. `python scripts/status.py` → `user .hermes` 显示 `same`（版本 + `SKILL.md` hash）。
2. `hermes skills list` 里能看到 `agent-project-ops`（本机实测：`1 local — enabled`）；或会话里发 `/agent-project-ops`。
3. 让它复述 17 条硬规矩中的任意三条；能复述即加载成功。
4. 项目级：启动时不应再出现「project skill(s) found but not loaded」提示。

## 4. 与 Pi / DSH 的差异

| 项 | Pi | DSH | Hermes |
| --- | --- | --- | --- |
| 安装根 | `~/.pi/agent/skills`、`.pi/skills` | `~/.dsh/skills`、`.dsh/skills`、`~/.agents/skills` | `$HERMES_HOME/skills`（Win: `%LOCALAPPDATA%\hermes\skills`）、`.hermes/skills`、`.agents/skills` |
| 项目技能信任 | `/trust` | 无 | `hermes skills trust` |
| 发现深度 | 递归 | 只一层 | 递归（名字 = 相对路径） |
| 可被 runtime 改写 | 否 | 否 | **是**（curator 可改本地技能） |
| 生效时机 | 新会话 | 新会话 | 下次 compaction 或 `/reload-skills` |

我们刻意**不加** `metadata.hermes`：条件/配置变量是 Hermes 特有能力的入口，不是这个 skill 需要的；加第二份适配只会漂移。

## 5. 副本被改了怎么办

Hermes 的 curator 是本机唯一会「自己动技能目录」的 runtime。发现副本漂移：

```bash
python scripts/status.py                  # 看 DIFF
python scripts/install.py --hermes --force  # 旧副本改名到 skills.backups/，不删除
```

`agent_doctor.py` 的 C18 也会把 `kind: "dist"` 的副本按版本 + `SKILL.md` sha256 比对，报「副本被改过」。

## 6. 已知限制

- 全局副本归 Hermes 所有：它升级/整理技能时可能改写内容；真相源始终是本仓，`status.py` / C18 负责发现。
- 项目技能不信任就不加载，且 Hermes 只会提示一次；换机器要重新 trust。
- 分类子目录会改变技能名（`productivity/x`），我们不用分类，保持裸名 `agent-project-ops`。
- 未实测项：Hermes 桌面端（Desktop）的技能列表刷新时机。以 CLI 为准；桌面端没验证就写 UNVERIFIED。
