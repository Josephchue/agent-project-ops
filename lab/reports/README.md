# lab/reports：发布了什么，没发布什么

本目录是实验的**结论层**，不是原始数据层。

## 已发布

| 文件 | 内容 |
| --- | --- |
| `scoreboard.md` | R1/R2/R3 每臂每轮的六维得分与总分（口径在文件末尾） |
| `findings.md` | v5 全量结果 + 回退版附录（§1–§6），工具实测（§8） |
| `STATE.md` | 30 行以内的当前状态（每轮覆盖） |
| `evidence-manifest.json` | 每个 run 的 `score.json` 与轮级判定文件的 sha256；**由 `lab/evidence_manifest.py` 生成** |

判据与设计在 `lab/PROTOCOL.md`（冻结，只追加 §12/§13）；操作在 `lab/RUNBOOK.md`。

## 未发布（有意）

| 对象 | 为什么不进仓 |
| --- | --- |
| `runs/` | 原始 transcript 含模型原文、工具输出与本机路径；30M / 1871 文件；隐私与体积 |
| `tools/` | 3G 第三方安装物（Hermes/hwiki/agnix 等），许可证各不相同 |
| `.pi/` | 本机 skill 链接，不可移植 |

## 怎么核对

1. 汇总数字：读 `scoreboard.md`，口径行写明「确定性 75 分 + 交接 10 + 报告 5，归一到 100；成本/上下文未采集」。
2. 逐 run 判定：用 `evidence-manifest.json` 里的 `score_sha256` 对照本地 `runs/<key>/score.json`。
   任何一条对不上，说明本地数据与发布时的结论不同源，应视为 UNVERIFIED。
3. 想复跑：`lab/RUNBOOK.md` 给了 `prepare_round → workflow → score_round → prepare_judges → collect_judges` 的完整命令。

## 重新生成清单

```bash
python lab/evidence_manifest.py
```

需要本地存在 `runs/`；没有就返回 1 并说明原因（不会伪造空清单）。

## 未验证项（与 `docs/roadmap.md` 一致）

- 成本与上下文纪律：**未采集**（rubric 10 维实跑 8 维）。
- 交接四问：实测 0.75–0.80，未达 80% 阈值。
- 每臂 3–9 跑，只取方向性结论，不作统计显著性声明。
