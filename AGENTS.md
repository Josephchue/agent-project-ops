# AGENTS.md（agent-project-ops 生产仓）

> 这里是 **SKILL 产品仓**，不是实验场。
> 产品：`skills/agent-project-ops/`。实验装置与历史结论：`lab/`（只读，判据冻结）。
> `tools/`（3G 第三方安装）与 `runs/`（原始 transcript）不入库，见 `.gitignore`。

## 读顺序

1. `README.md` — 安装、用法、证据与边界。
2. `CHANGELOG.md` + `VERSION` — 当前版本与最近改动。
3. `skills/agent-project-ops/SKILL.md` — 产品入口（路由 + 17 条硬规矩）。
4. 需要背景时再读 `lab/PROTOCOL.md` 与 `lab/reports/`。

## 开工前

```bash
python scripts/check.py                          # 必须全绿；退出码 0
python -m unittest discover -s tests -v          # 65 项契约/红绿测试
python scripts/status.py                         # 版本 / hash / 项目链接
```

## 改动规则

- 产品改动只动 `skills/agent-project-ops/`；一个事实一处，其余放指针。
- 本仓是**唯一真相源**：不改 `~/.pi/agent/skills` 副本；部署走 `python scripts/install.py --pi --force`，模型见 `docs/entrypoints.md`。
- 版本三联一致：`VERSION`、`package.json`、`SKILL.md` 的 `metadata.version`；由 `scripts/check.py` 校验。
- 改完：`check.py` + `unittest` → Pi 里 `/reload` → `CHANGELOG.md` 记一行（版本 + 证据）。
- 改 doctor 判定逻辑：先补红样本（`tests/test_doctor_checks.py` 或 `--self-test`），再让绿通过。
- 新增规则必须可判：机器可查，或写清「谁/何时看」；否则不写。

## 红线

- `lab/fixtures`、`lab/arms`、`lab/reports`、`runs/` 是历史证据：不覆盖、不改写；新实验放新目录。
- `lab/PROTOCOL.md` 判据冻结；变更只追加 §12 / §13。
- 不提交 `tools/`、`runs/`、`.pi/`；不把密钥、真实名单、内部绝对路径写进仓库与示例。
- 不改用户级/全局 skill；安装走 `scripts/install.py`。
- 不批量删除；不 `rm -rf` / `Remove-Item -Recurse`；一个工作区一个写者。
