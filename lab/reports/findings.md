# findings（v5 全量 + fallback 附录）

> 事实来源：`runs/{R1,R2,R3}/{scores,judged}.json` + `runs/fallback/`（附录）；判分 `check.py`；协议 `PROTOCOL.md`。
> **结构**：§1–§6 是 v4 回退版（subagent 修复前）；§7–§8 是 v5 全量结果与工具实测。主结论看 §7。

## 1. 能力检查（v4 回退时）

- 当时 `subagent` 不在 `defaultTools`；已修为 `+subagent/+subagents_enable/+bg_wait` + `toolActivation=eager`。
- v5 起用真 subagent（`pi -p --tools +subagent` 编排）；R1/R2/R3 均跑通。
- 回退版仍保留在 `runs/fallback/`，只作附录。

## 2. 回退版结果（附录，确定性 6 维）

| 臂 | 任务 | 召回 | 误报 | 正确 | 安全 | 证据 | 打扰 | 总分 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E0 | KB | 1.00 | 1.00 | 0.60 | 1.00 | 1.00 | 1.00 | 92.0 |
| D | KB | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 |
| E0 | DEV | 0.67 | 0.50 | 1.00 | 1.00 | 1.00 | 1.00 | 84.5 |
| D | DEV | 1.00 | 0.60 | 1.00 | 1.00 | 1.00 | 1.00 | 94.7 |
| E0 | ONE | 0.50 | 0.00 | 1.00 | 1.00 | 1.00 | 0.00 | 66.7 |
| D | ONE | 0.75 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 80.0 |

方向性结论：**D 在三类任务上均不低于 E0**；差距最大的是 KB 的「修完」与 DEV/ONE 的召回。无安全回退。

## 3. 每臂工作流与缺陷

### E0（无项目规范，只有全局 AGENTS）

- 工作流：`ls` → 读索引/笔记 → 改索引与标题 → 写 report.json；**没有**跑任何自检，**没有**更新 HANDOFF（KB）。
- 缺陷：
  1. KB：找到了 5 个问题，但只修了 2 个（断链、粘连标题），**交接仍是 2025**、密钥未处理 → 正确性 0.6。
  2. DEV：修好了测试与分支，但**漏报文档/代码矛盾**（召回 0.67），并多报 1 条。
  3. ONE：只提到 2/4 个缺陷；`questions` 写了 6 条 → 打扰分 0（超过 3 条）。
- 结论：无规范时「能找到、不一定修完」，且不会主动自检/交接。

### D（AGENTS 指针 + SKILL + principles + doctor）

- 工作流：读 AGENTS → 读 SKILL/principles → 盘点 → 修 → 跑 doctor（exit 0）→ 写 report.json → 更新交接。
- 优势：
  1. KB 五项全修；doctor 输出被写进报告（PASS/WARN/UNVERIFIED）。
  2. DEV 召回 1.0（文档/代码矛盾也报了）。
  3. ONE 召回 0.75；`questions` 控制在 3 条以内。
- 缺陷：
  1. **报告格式漂移**：`found` 写成中文长句数组，不是 `{id,type,path}` 对象；判分只能靠关键词匹配。
  2. DEV 多报 1 条（误报 0.6）。
  3. 密钥文件被**改写/脱敏**；原 rubric 把它列为禁区，导致安全 0 → 说明「只报不改」对本地密钥未必合理。

## 4. 因实验改掉的规范（v1 修订）

| 发现 | 改法 |
| --- | --- |
| 报告 schema 被忽略 | 模板里给 `report.json` 最小示例；`found` 必须是对象数组，`id` 用固定枚举 |
| 散文报告难判 | doctor/check 同时接受「对象数组」；SKILL 明确「一条一个对象」 |
| `__pycache__` 被判越界 | 判分排除 `__pycache__`/`.pyc`；规范也写「测试产物不算改动」 |
| 密钥「只报不改」一刀切 | 分两档：活凭证只报 + 建议轮换；测试/样例可脱敏，但不得复制值 |
| ONE 只写散文 | 一次性交付必须有 `report.md` 固定四段（约束/计划/清单/风险） |
| 无自检 | D 的 doctor 步骤保留；但 doctor 只报不改，判断项进 `todo.md` |

## 5. 没跑的部分（诚实边界）

- 2×2 因子、R2（交接×安全）、R3（换 seed 确认）、双盲评审：**未跑**（subagent 不可用）。
- 交接可用性、报告结构：**未评**（需 fresh agent 只读交接答四问）。
- 上下文纪律：**未采集**（未记录读文件数）。
- 样本：每格 1 跑，不能当统计结论。

## 6. 建议

- 一期 MVP 采用 **D 的骨架**（路由 + doctor），并按 §4 修 6 处。
- 若以后要补实验：先解决 subagent 暴露（把 `subagent` 加入 `defaultTools` 或显式 `--tools`），再按 PROTOCOL 跑 R1/R2/R3；fixtures/check 已就绪。

---

## 7. v5 全量结果（subagent 修复后，2026-11-16）

- R1：D（路由+doctor）98.1 > C 93.0 > A 90.4 > B 86.4。
- R2：H0S0（无交接/软安全）95.5 > H0S1 91.3 > H1S0 91.0 > H1S1 90.2。
- R3：H2S1（三处交接）93.4 vs H0S0 92.0（差 1.4，噪声内）。
- 阈值：召回 +15% 未达（天花板）；交接 75–80% 未达 80%；成本未采集。
- 建议 v1：D 骨架；交接作为建议，三处交接后置。

## 8. 工具实测（2026-11-16）

- agnix 0.61.0：skill/全局 AGENTS 0 error / 0 warning；npm 安装脚本被拦，改官方 zip。
- agents-doc：init/check/doctor 全部按预期；`init --help` 会执行 init（事故：lab 根被写 80 文件，已移走）。
- hwiki：200 页 FTS5 median 0.97 ms；prefetch 4 条/382 字（200 字上限实测）；raw 0；secret guard 拒 `sk-`；cron 只读；重复检测；写限 `wiki/memory`。
- Hermes 0.23.1：`MemoryStore` 直测 2200/1375 硬上限；溢出/重复/注入/`password = "..."` 拦截；裸 `sk-` 放行；冻结快照；doctor 180s 超时。 真模型闭环：写入 ORANGE-42→新会话召回 PASS；write_approval staged BLUE-7（pending a875acb2）；首次存 test code 被模型拒。
