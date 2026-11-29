# 贡献指南

> 本仓是 `agent-project-ops` 这个 Pi skill 的生产库。产品在 `skills/`，实验装置与历史结论在 `lab/`（只读）。

## 可以改什么

| 区域 | 规则 |
| --- | --- |
| `skills/agent-project-ops/` | 欢迎：规则、模板、doctor 检查项 |
| `scripts/`、`tests/` | 欢迎：仓库工具与回归测试 |
| `docs/`、`README.md` | 欢迎：说明与证据 |
| `lab/PROTOCOL.md` | **不改判据**；变更只能追加 §12 / §13 |
| `lab/fixtures/`、`lab/arms/`、`lab/reports/`、`runs/` | 历史证据，不覆盖、不改号；新实验开新目录 |

## 环境

- Python 3.10+，**无运行时第三方依赖**（doctor、check、install、status 都是标准库）。
- 可选：`ruff`（CI 用 0.16.7）。
- 不要求 Node；`package.json` 只用于 Pi 包发现，不参与运行。

## 本地流程

```bash
python -m unittest discover -s tests -v   # 44 项，约 30s
python scripts/check.py                   # 版本三联 / 结构 / 链接 / doctor 自测 / agnix
ruff check .                              # 可选；CI 会跑
```

改 skill 后：Pi 里 `/reload`，确认 `/skill:agent-project-ops` 指向本仓 `skills/agent-project-ops`。

## 改规则的硬要求

1. **可判**：新规则要么机器可查（进 doctor 的 C 编号），要么写清「谁 / 何时看」。两条都不占，不写。
2. **先红后绿**：改 doctor 判定前，先在 `--self-test` 或 `tests/test_doctor_checks.py` 加一个必须 FAIL 的坏样本；红转绿才算完成。
3. **一处定义**：同一事实只在一个文件写正文，其余放指针；`scripts/check.py` 会校验版本三联，别再手抄。
4. **三态**：PASS / FAIL / 未验证。查不了就写未验证，不写通过。

## 版本与 CHANGELOG

1. 同时改 `VERSION`、`package.json`、`SKILL.md` 的 `metadata.version`。
2. `CHANGELOG.md` 顶部加一节：版本 + 日期 + 改动 + 证据。
3. `python scripts/check.py` 必须 `FAIL 0`。
4. 维护者打 tag（如 `v1.4.0`）。

## 提交前检查表

- [ ] `python -m unittest discover -s tests` → OK
- [ ] `python scripts/check.py` → `FAIL 0`
- [ ] `ruff check .` → 无报错（如装了 ruff）
- [ ] `git status` 里没有 `tools/`、`runs/`、`.pi/`、`__pycache__`
- [ ] 没有密钥、真实名单、本机绝对路径进入 diff
- [ ] 文档与代码同源：改了检查项，`SKILL.md` §6 和 `README.md` 的表格一起改

## 语言

文档与 skill 内容用中文；代码标识符、命令、日志用英文。新增英文文档需单独讨论（1.4 不混入双语）。

## 不接受的改动

- 为了让测试变绿而收窄需求或放宽判据。
- 批量删除、`rm -rf` / `Remove-Item -Recurse`、未经说明的重命名。
- 把 `lab/` 的历史数字改成「现在更好看」的新数字。
- 把第三方轮子整包塞进仓库（只借规则/脚本，并在 `docs/third-party.md` 署名）。
