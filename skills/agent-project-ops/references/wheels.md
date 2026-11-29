# 找轮子：先找现成的，再决定造不造

> 用途：遇到「需要一个能力」时，先花 15 分钟找轮子；找不到、或代价更高，才自己写。
> 本机已实测过的轮子与坑见 §6。

## 1. 先问三个问题

1. 这是**一次性**需求，还是会反复出现？（一次性 → 不装，手做）
2. 它属于哪一层：指令 / 流程 / 技能 / 记忆 / 质量与安全 / 分发？
3. 装上以后，**谁维护**？（无人维护 = 负债）

## 2. 去哪找

| 源 | 适合 | 注意 |
| --- | --- | --- |
| <https://skills.sh> | Agent skill（单文件、可读） | 安装量≠质量；看 SKILL.md 正文 |
| GitHub topic / awesome 列表 | 框架、工具、模板 | star 只作规模参考 |
| npm / PyPI | CLI、库 | 看 `bin`、install scripts、依赖数 |
| 官方文档 | 厂商工具（Hermes、Pi、Codex） | 文档有立场；以实测为准 |
| 现有项目 | 自己已经装过的 | 先 `ls ~/.pi/agent/skills`、`npm ls -g` |

## 3. 评估清单（按顺序，任一项不过就停）

- [ ] **许可**：MIT/Apache 可试；NOASSERTION / 无 LICENSE 先问。
- [ ] **活跃**：最近 6 个月有提交；issue 有人回。
- [ ] **可跑**：有 `--help`、测试或最小示例；不是只读 README。
- [ ] **依赖**：不引入大包/守护进程/网络服务；能卸载。
- [ ] **成本**：常驻 token、每次调用费用、安装体积。
- [ ] **安全**：是否要凭证、联网、写盘、装 install script；能否沙箱。
- [ ] **副作用**：是否会改 PATH/全局配置/默认 home；装前备份，装后能还原。
- [ ] **重复**：本机是否已有同类；能不能用现成的组合。

## 4. 沙箱试跑（不碰真实项目）

```bash
mkdir -p /tmp/wheel-test && cd /tmp/wheel-test
# 1) 只读帮助（注意：有些 CLI 的 --help 会执行初始化，见 §6）
tool --help
# 2) 最小样例：一份假数据、无凭证、无网络（能断网就断）
# 3) 看它写了什么：find . -newer marker -type f
# 4) 看 env：PATH/XDG/HOME 有没有被改；有安装器的，先备份再装
# 5) 读源码里的网络/写盘/exec 调用
```

**判定**：能在一个临时目录里完成「输入 → 输出 → 清理」才算可试；需要登录/联网/全局安装的，先记录阻塞点，不硬装。

## 5. 采纳记录（写进 `decisions.md`）

```markdown
## <日期> 采纳/拒绝 <工具>
- 层：指令/流程/技能/记忆/质量/分发
- 取什么：<一个具体能力>
- 不取什么：<明确排除>
- 证据：<命令输出/文件:行/测试结果>
- 代价：<依赖/常驻/维护>
- 退出方式：<怎么卸载/回滚>
```

## 6. 本机实测与坑（2026-11-16）

| 工具 | 结果 | 坑 |
| --- | --- | --- |
| `agnix` 0.61.0 | 对 skill 校验 0 error / 0 warning；对全局 AGENTS 0 error | npm 装包时 install script 被拦，需下 GitHub release zip；`--target` 是顶层参数，不是 `validate` 子命令 |
| `agents-doc` | `init` → `check` 通过；手改生成文件 → `check` exit 1；`doctor` 写 todo | **`init --help` 会直接执行 init**，并在当前目录写 80 个文件；必须在空临时目录跑 |
| `hwiki` | 200 页 FTS5：召回 1 条、raw 0 条、median 0.97 ms；prefetch 4 条/382 字（200 字上限实测）；密钥拦截、重复检测、cron 只读、写限 `wiki/memory` | Windows 默认 GBK 读文件会 UnicodeDecodeError；用 `PYTHONUTF8=1`；CLI 测试 37/38（路径显示差异） |
| Hermes 0.23.1 | `MemoryStore` 直测：2200/1375 硬上限、溢出报错、重复拒绝、注入/赋值型密钥拦截、冻结快照；**裸 `sk-` 不拦**；**真模型写入→新会话召回 PASS；审批 staged PASS** | 安装器会改用户 PATH（已清 lab 条目，保留 AppData）；`hermes doctor` 可能卡在 dashboard/auth（180s 超时）；首次存 “test code” 被模型拒（模型级安全，不是工具 bug） |
| `chinese-de-ai-writing` | MIT；`zh_ai_scan.py` 10 项实测特征 + 人机基线；审稿/改稿/信息守恒规则；只报告不打分 | Windows 终端需 `PYTHONUTF8=1`；知识库章节编号会被当 A5 误报；不要整包安装，只取需要的 scanner/规则 |

## 7. 项目级部署（长期需要时）

不是每个项目都装。满足「反复写给人看 + 有明确 register」才部署。

1. **定版**：repo/commit 或 tag、license、sha256；禁止 `latest`。
2. **vendor**：放 `.agent/tools/<tool>/`；`.gitignore` 加 `.agent/tools/`；不全局安装。
3. **清单**：`.agent/tools.lock.json` 进 git（模板 `assets/WHEEL-MANIFEST.template.json`）；含 source/commit/sha256/license/install/fallback。
4. **运行**：只读；输出到 `todo.md`/报告；缺失写 UNVERIFIED；不自动改正文。
5. **记录**：在 `AGENTS.md`/`decisions.md` 写「为什么装、怎么升级、怎么回退」。
6. **升级**：重算 sha256；不要手改 vendor 文件；lockfile 与文件不一致就停。

示例：`chinese-de-ai-writing` 的 `scripts/zh_ai_scan.py`（MIT）——只复制 scanner + LICENSE 到项目 `.agent/tools/zh-ai-scan/`，lockfile 记录 commit/sha256；不整包安装。

## 8. 不找轮子的情况

- 需求只出现一次，且 10 分钟内能手做。
- 轮子需要常驻服务/凭证，而任务只是一次性。
- 轮子的规则/格式与本机冲突，改造成本高于自写。
- 无法在沙箱里验证（不透明、闭源、要登录）。
