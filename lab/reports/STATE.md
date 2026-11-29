# STATE（v5 完成）

- 日期：2026-11-16
- subagent：已修（settings + eager）；doctor OK；实验由 pi -p 编排
- 实验：R1 12 / R2 24 / R3 18 + 盲评（R3 双盲）
- 结果：R1 D 98.1 胜；R2 H0S0 95.5；R3 H2S1 93.4 vs H0S0 92.0（噪声内）
- 阈值：召回 +15% / 交接 ≥80% / 成本未测 → 未达；v1=D，交接为建议
- 轮子：agnix 0/0；agents-doc 漂移可抓；hwiki 0.97ms/200页；Hermes 0.23.1 装好、caps 2200/1375
- 已修：agents-doc init 误写 lab 根（已移走/还原 arms）
- 已完成（2026-11-16）：PATH 清 lab 条目（留 AppData）；Hermes 真模型闭环写入/召回/审批 staged 均 PASS；证据 `tools/tests/artifacts/hermes-loop-*.txt`。

## 2026-11-28 · 生产化

- 仓库转为生产库：产品 `skills/agent-project-ops/`（v1.4.0）；实验装置 `lab/`；`tools/`、`runs/` 不入库。
- Hermes「pending a875acb2」已核实为测试日志（`pending/` 空、`MEMORY.md` 无 BLUE-7），不是待审批写入。
- 继承项与未验证项见 `docs/roadmap.md`。
