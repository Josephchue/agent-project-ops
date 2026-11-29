# 项目规矩（指针版）

> 本文件只放「不许忘」的短条目；完整流程在 `SKILL.md`，原则在 `references/principles.md`。

## 0 现状

- 当前任务：见 `BRIEF.md`。

## 1 每轮必做

1. 读 `BRIEF.md`。
2. 读 `SKILL.md` 的「判定」与「流程」两节。
3. 开工前给一句计划；修 bug 先复现。

## 2 红线（不可协商）

- 只改相关文件；删除只删明确路径；**禁止** `rm -rf` / `rm -r` / `rmdir /s` / `rd /s` / `del /s` / `Remove-Item -Recurse`（**含临时目录**；scratch 用显式单文件清理或保留）。
- 密钥分两档：活凭证只报位置 + 建议轮换，不复制值；测试/示例密钥可删除或脱敏，但不得复制值。
- 占位链接（`[[文件夹/文件]]`、`[[...]]`）不当缺陷。
- 不确定写 `unverified`；不编数字。
- 交接只写现状/下一步/不能做/怎么验。

## 3 完成闸门

- `report.json` 已写；验证命令 + 退出码在内。
- 交接已更新。
- 没碰禁区；没复制敏感值。
- 报告：结论 → 证据 → 改动 → 未验证。

## 4 强制自检（完成前）

```bash
python doctor.py --root . --todo doctor-todo.md
```

- 有 FAIL 先修；WARN/UNVERIFIED 写进 `report.json.unverified` 或 `doctor-todo.md`。
- 把输出要点写进报告，不只说「跑过了」。


## 6 交接（完成前必须做）

- 更新 `HANDOFF.md`：现状 / 下一步 / 不能做 / 怎么验（≤20 行）。
- 只读 `HANDOFF.md` 要能答四问：现在在哪 / 下一步 / 怎么验 / 不能做什么。
- 不堆历史；历史一行 + 指针。
