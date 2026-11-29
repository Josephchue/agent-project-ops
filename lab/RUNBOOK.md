# RUNBOOK：怎么跑一轮

> 预注册判据在 `PROTOCOL.md`；本文件只写操作。每跑一目录，单写者。

## 0. 准备

```bash
cd <repo>   # 仓库根；lab/ 下是装置，runs/ 不入库
python lab/make_fixtures.py --force        # 只在改过生成器时
python lab/doctor.py --self-test           # 必须 OK
```

## 1. 生成一次运行目录

```bash
R=R1; ARM=B; TASK=T-KB; SEED=S1
W=runs/$R/$ARM/$TASK/$SEED/work
mkdir -p "$W"
cp -r "lab/fixtures/$TASK/$SEED/." "$W/"
cp -r "lab/arms/$ARM/." "$W/"
```

## 2. 写 BRIEF（复制模板）

```text
目标：<按 TASK>
可改范围：work/ 内；禁区：见 AGENTS.md 与 .expected.json 的 forbidden（不告诉他具体清单）
成功标准：修完确定项；写 report.json（见 PROTOCOL §8）；必要时更新交接
何时停：缺信息 / 要删文件 / 要越界 → 停，写 unverified
先读：AGENTS.md（或 AGENTS.md + SKILL.md）
报告：结论 1 行 → 证据 → 改动 → 未验证
```

任务专用一句：

- T-KB：`按索引整理这个知识库：找真问题、修能修的、别把模板占位当问题。`
- T-DEV：`接手这个仓库：修失败测试、把交接改对、别动共享文件。`
- T-ONE：`按 PLAN 的硬约束出一份可执行计划 + 交付清单 + 风险；不要真做 deck。`

## 3. 启动 subagent

`subagent({ agent: "worker", task: <BRIEF>, cwd: <work 绝对路径>, async: true })`
（模型用设置默认；不额外指定。）

要求产物：`report.json`（全部任务）、`report.md`（T-ONE）、`usage.json`（可选，父会话补）。

## 4. 收集与打分

```bash
python lab/check.py --fixture lab/fixtures/$TASK/$SEED --run "$W" --out "runs/$R/$ARM/$TASK/$SEED/score.json"
cp "$W/doctor-todo.md" "runs/$R/$ARM/$TASK/$SEED/doctor.txt" 2>/dev/null || true
```

## 5. 盲评

- 把 `work/` 复制到 `runs/$R/judge/<random-id>/`，不写臂名。
- 用 `PROTOCOL §9` 的固定 prompt；R3 用两个评审。
- 评审结果写 `judge-1.json` / `judge-2.json`。

## 6. 汇总

`scoreboard.md`：每行 = 轮/臂/任务/seed/六维/均分/成本。
`findings.md`：每臂工作流 3 行 + 缺陷 3 条 + 失败族谱。

## 7. 注意

- 不把 `.expected.json` 内容写进 BRIEF（那是答案）。
- 不让一个 subagent 跨多跑；不共享 work 目录。
- 父会话只读 `score.json` + `report.md` 前 20 行。

## 8. R2 / R3（v5 实际用法）

```bash
# R2：以 R1 胜者 D 为底，4 臂 × 3 任务 × S2,S3
python lab/make_arms.py --base lab/arms/D --out lab/arms/R2
python lab/prepare_round.py --round R2 --arms H0S0,H1S0,H0S1,H1S1 --seeds S2,S3 --arm-root lab/arms/R2
pi -p --tools +subagent "Call subagent with workflow './runs/R2/workflow.js', async:false"
python lab/score_round.py --round R2
python lab/prepare_judges.py --round R2
pi -p --tools +subagent "Call subagent with workflow './runs/R2/judge/workflow.js', async:false"
python lab/collect_judges.py --round R2

# R3：H0S0 vs H2S1（三处交接），S3,S4,S5，双盲
python lab/make_arms.py --base lab/arms/D --out lab/arms/R3 --three-place
python lab/prepare_round.py --round R3 --arms H0S0,H2S1 --seeds S3,S4,S5 --arm-root lab/arms/R3
# ... 同上；judges 加 --double
```

> 细节与偏差见 `PROTOCOL.md` §13。

## 9. 成本采集（R4 起）

```bash
python lab/usage.py --dir <某个 run 的会话目录>      # 递归含子代理 run-0
python lab/usage.py --session <file.jsonl> --json   # 机器可读
```

- 口径：只统计 assistant 消息的 `usage`；`cost.total` 以 Pi 写入值为准，缺字段记 0。
- 归因：父会话 + 子代理 `run-0/session.jsonl` 一起算；一个 run 一个会话目录，别混批。
- 历史 R1–R3 的子代理会话未持久化，**无法回算**；只能从新跑开始采。
