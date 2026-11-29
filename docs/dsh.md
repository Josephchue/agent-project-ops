# DSH（DeepSeek Harness）适配

> 结论：**同一份 `skills/agent-project-ops/SKILL.md` 在 DSH 和 Pi 上都能用**，不需要维护第二个版本。
> DSH 的文件系统 skill 提供方（`@deepseek-ai/dsh-skill-filesystem`）与 Pi 的约定基本同源，差别只在安装路径。

## 1. 依据

DSH 的 skill 发现规则（摘自 `dsh-skill-filesystem` 的 README，0.0.1-rc.3）：

| Rank | 来源 | 路径 |
| --- | --- | --- |
| 100 | project-dsh | `<project>/.dsh/skills` |
| 200 | project-agents | `<project>/.agents/skills` |
| 400 | user-dsh | `~/.dsh/skills` |
| 500 | user-agents | `~/.agents/skills` |

- bundle 形式：`<root>/<name>/SKILL.md`（**只认一层**，不递归）
- 平铺形式：`<root>/<name>.md`
- frontmatter：必填 `name`、`description`；可选 `whenToUse`、`metadata`、`disable-model-invocation`、`user-invocable`
- `name` 必须 kebab-case

我们的结构正好是 `<root>/agent-project-ops/SKILL.md`，frontmatter 只有 `name` / `description` / `license` / `metadata`，没有驼峰调用开关。

## 2. 安装

**A. 只给 DSH 用（用户级）**

```bash
python scripts/install.py --dsh
# → ~/.dsh/skills/agent-project-ops
```

**B. 给 DSH + 其他 harness 共用（推荐）**

```bash
python scripts/install.py            # 默认 → ~/.agents/skills
```

Pi、DSH 以及走 `.agents` 约定的工具都会扫到。

**C. 项目级（随仓库走）**

```bash
cd <你的项目>
python <本仓>/scripts/install.py --scope project --dsh
# → <项目>/.dsh/skills/agent-project-ops
```

**D. 链接而不是复制（开发时用）**

```bash
python scripts/install.py --dsh --link
```

Windows 下 `--link` 用 junction，不需要管理员。

## 3. 验证

1. 启动 DSH（`dsh` 或其 Web/Headless 入口），新开会话。
2. 模型目录里应出现 `agent-project-ops`，描述以「Design, scaffold, audit…」开头。
3. 让它读一次 `SKILL.md` 并复述 17 条硬规矩中的任意三条；能复述即加载成功。
4. 在本仓可以先用 `python scripts/status.py` 确认副本 hash 与真相源一致。

## 4. 与 Pi 的差异

| 项 | Pi | DSH |
| --- | --- | --- |
| 安装根 | `~/.pi/agent/skills`、`.pi/skills` | `~/.dsh/skills`、`.dsh/skills`、`~/.agents/skills` |
| frontmatter 额外字段 | `license` 等 | 解析为开放对象，忽略未知键 |
| 调用开关 | `disable-model-invocation` | 同名，但**必须布尔**；驼峰会被拒绝并丢弃整个 skill |
| 发现深度 | 递归 | **只一层** |
| 状态 | 稳定 | Developer Preview（0.2.x），路径与字段可能变 |

我们刻意**不加** DSH 专属字段：`whenToUse` 是可选的，描述里已经写了中英文触发词；加第二份适配文件会漂移。

## 5. 朋友怎么拿

方式一：克隆后装

```bash
git clone --depth 1 https://github.com/Josephchue/agent-project-ops
cd agent-project-ops
python scripts/install.py --dsh
```

方式二：只取 skill

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/Josephchue/agent-project-ops
cd agent-project-ops
git sparse-checkout set skills
mkdir -p ~/.dsh/skills
cp -r skills/agent-project-ops ~/.dsh/skills/
```

方式三：npm 包（里面也带 `skills/`）

```bash
npm pack agent-project-ops
tar -xzf agent-project-ops-*.tgz
cp -r package/skills/agent-project-ops ~/.dsh/skills/
```

## 6. 已知限制

- DSH 是 Developer Preview；升级后先跑一次 `python scripts/status.py`，再让模型复述规则。
- DSH 的 watcher 不会因 `references/` 变更刷新目录，但正文在每次 `skill(name)` 时重读——改完新开一轮对话即可。
- 如果 DSH 报 frontmatter 无效，先用 `python -m unittest discover -s tests` 跑本仓的兼容性测试，再对照上面第 1 节的字段表。
