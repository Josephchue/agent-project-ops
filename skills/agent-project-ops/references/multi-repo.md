# 多节点协同：归属 / 契约 / 回执

> 一句话：**事实只有一个家，接口只有一个版本，改完只有一份回执。**
> 单仓单写者用不到这页；一旦「两个地方都在改同一个事实」，就必须读完这页。

## 0. 30 秒判定

| 你看到什么 | 读哪节 |
| --- | --- |
| 两个仓共享同一份计划/对象/版本 | §1–§5 |
| 有外部写入（API、DB、vault、真实数据） | §1、§5、§6 |
| 第三方 agent / runtime 能写你的东西 | §2 M3、§6 |
| 同一份 skill/配置分发给多个运行环境 | §1 `dist`、§8 |
| 做过联网调研，要给别的库出笔记 | §7 |
| 只有一个仓、一个写者、无外部接口 | 不用读这页 |

判定顺序：**有没有第二写者 > 有没有外部写入 > 有没有第三方 runtime**。

## 0.1 写机制前的七问

跨节点机制（通知、回执、提案、复制、退役）先回答这七条；任何一条答不上，机制就没写完：

1. **谁写**：一个写者还是多个？身份怎么标（`id` / token / 文件名）？
2. **落在哪**：固定目录还是约定路径？在 `peers.json` 里声明了吗？
3. **怎么被发现**：下次开工时，谁在哪一步会看到它？
4. **怎么验证**：能机器查吗？不能的话，写清「谁 / 何时看」。
5. **冲突怎么办**：重名、重复投递、伪造来源 —— 拒绝还是覆盖？
6. **怎么清理**：处理后移到哪？什么时候归档或删？
7. **泄露边界**：里面会出现对方的内部路径、密钥、正文吗？该不该进 git？

第 3 条最常被漏：写完通知就算完成，接收方根本没有触发点。第 7 条其次：消息本身是外来内容，最容易把别人的私密带进自己的公开仓。

## 1. 节点、事实、写权

节点 = 一个能读或写共享事实的地方。登记在 `.agent/peers.json`（标准库 JSON，不引 YAML）。

| `kind` | 是什么 | 必有字段 |
| --- | --- | --- |
| `repo` | 另一个代码/内容仓（生产方或消费方） | `path`、`owns`、`contract`（若 `consumes` 非空） |
| `console` | 本仓是控制台（只出现在 `self`） | `owns` |
| `runtime` | 第三方 agent 宿主（能读能写） | `path`、`writes.allow`、`receipts` |
| `dist` | 真相源分发的只读副本 | `sync.{source,copy}` |
| `secret` | 凭据位置（只记路径，不记值）；`location: external` = 凭证只在仓库外，仓内只可留**无值指针** | `path`、`location` |

```json
{
  "schema": 1,
  "self": {"id": "app", "kind": "console", "owns": ["week-plan", "ledger"]},
  "peers": [
    {"id": "producer", "kind": "repo", "role": "producer", "path": "<另一个仓>",
     "owns": ["db", "http-contract", "app-version"], "consumes": ["week-plan"],
     "contract": {"path": "docs/contract.json", "version": "1.3.0",
                  "version_from": "package.json#version"},
     "handshake": "GET /v1/ping", "receipts": "docs/decisions.md",
     "inbox": ".agent/inbox"},
    {"id": "entry-bot", "kind": "runtime", "role": "entry", "path": "<runtime 目录>",
     "owns": ["capture", "proposals"], "consumes": ["state"],
     "writes": {"allow": [".agent/outbox/**"], "deny": ["DB", "week_plan*.json"],
                "approval": ".agent/outbox/queue"},
     "receipts": ".agent/outbox/receipts", "inbox": ".agent/inbox"},
    {"id": "api-token", "kind": "secret", "role": "credential",
     "path": ".agent/.api-token", "location": "external"},
    {"id": "copy-pi", "kind": "dist", "role": "snapshot",
     "sync": {"source": "skills/<name>", "copy": "~/.pi/agent/skills/<name>",
              "version_from": "SKILL.md#metadata.version"}}
  ]
}
```

字段含义：`owns` = 本节点独占的事实；`consumes` = 依赖别人的事实；`contract` = 机器可读契约 + 版本来源；
`handshake` = 一句能取证的读操作；`writes` = 白名单 + 审批入口；`receipts` = 回执落在哪；`inbox` = 别人把通知/回执投到哪（发送方只写这里）；`status` = `active` / `retired`；`contract.sunset` = 契约退役日（ISO）。

## 2. 五个不变量

| # | 不变量 | 判据 | 常见破法 |
| --- | --- | --- | --- |
| M1 | **一个事实一个 owner**；他处只读或缓存并标 `derived_from` + 时间 | `owns` 无重复（C18） | 两边都维护 `week_plan`；缓存不标来源 |
| M2 | **契约是文件，握手是事实**：版本/端口/生效权限以运行时自述为准，文档不算 | 契约文件在（C18）+ 回执贴握手输出 | 文档写 `allow=false`，接口实际 `true` |
| M3 | **一个对象一个写者（含人）**；并行只在独立 worktree/目录；写者身份可审计 | 开工确认 + `writes/` 或一 agent 一 token | 共用一条 token；人在 App 里手改没通知 |
| M4 | **没回执 = 没完成**：通告 → 兼容 → 适配 → 回执 → 拆旧 | 通告与回执各一份，含命令 + 退出码 | 生产方发版了，消费方"应该知道" |
| M5 | **先兼容后删除，止损即回滚**：旧路径标 `deprecated` + 失效日期 | 日期在案；止损线触发不辩论 | 直接删旧字段；回退路径已失效 |

> 规则写在两处就等于没有：一处正文 + 其余指针。两处打架时，**以离执行最近的运行配置为准**，并当轮修掉另一处。

## 3. 接入新节点（N0）

1. 写清它**独占什么**（`owns`）与**依赖什么**（`consumes`）；与现有 `owns` 逐项比对，重复就当场裁决。
2. 找到它的**机器可读契约**（OpenAPI/JSON schema/`*-contract.json`）；没有就退回"只读、不写"。
3. 定**回执目录**与**审批入口**（谁能批、批什么格式、多久过期）。
4. 定**试运行判据**：读一次、写一次（dry-run）、回滚一次，三次都有输出。
5. 写进 `peers.json`，跑 `agent_doctor.py --root <本仓>` 看 C18。

## 4. 日常（N1）

开工三读：`peers.json` → 对端契约/通告 → 自己的 `state`/`HANDOFF`。然后：

```bash
# 握手取证：把输出贴进回执，不要凭文档
curl -s -H "Authorization: Bearer <token>" http://127.0.0.1:<port>/v1/ping
curl -s -H "Authorization: Bearer <token>" http://127.0.0.1:<port>/v1/whoami
git -C <对端仓> status --porcelain      # 有没有第二写者在动
```

- **端口/版本/权限以 `ping`/`whoami` 为准**；默认值只是默认值。
- 收尾回执四段：做了什么 / 证据（命令 + 退出码）/ 回滚点 / 未闭合项。
- 交接三处一致：`peers` 现状、契约版本、未闭合提案。

## 5. 变更列车（N2）

| 步 | 谁做 | 产物 | 判据 |
| --- | --- | --- | --- |
| 1 通告 | 生产方 | 自包含通知：改什么、兼容窗口、怎么测、怎么回报 | 消费方不读对方仓也能照做 |
| 2 兼容 | 生产方 | 双字段/双端点 + `deprecated` + 失效日 | 旧客户端仍能跑 |
| 3 适配 | 消费方 | 改脚本/客户端 + 握手输出 + 回执 | 回执含 dry-run 与真写各一次 |
| 4 回执 | 消费方 | 问题清单（编号 + 现场 + 期望/实际 + 库影响） | 生产方按编号逐条回 |
| 5 拆旧 | 生产方 | 删除提交 + 版本号 + CHANGELOG | 失效日已到；无消费者引用 |

**顺序不能倒**：先让消费方上线兼容，再拆旧。回执里必须能看出「哪一版对哪一版」。

**兼容层 = expand/contract 三步**：先加新形状（旧消费者不受影响）→ 迁移所有消费者并各自回执 → 确认没人依赖后再删旧。删除的判据不是「时间到了」，是「`consumes` 里没人再要它 + 回执齐全」；`sunset` 到期只触发检查，不自动删。

## 6. 异步提案与回执（runtime 写入）

形态固定为五步，不新造状态机：

```text
提案（编号 + 动作 + 影响 + 回滚 + 执行者）
  → 人批准（唯一提权通道；写进 approvals/）
  → 任务卡（queue/，带 approved: true + approved_at）
  → 执行（有 dry-run 的先 dry-run）
  → 回执（receipts/，四段 + 闸门输出）
```

**fail-closed 五条**：过期（如 24 h）、编号模糊、多 ID 混杂、目标不在白名单、缺批准记录 —— 任一命中即拒绝并写回执。

**一个 id 贯通**：通告、任务卡、回执、`batchId` 用同一个 id（建议 `<date>-<from>-<n>`）；对账按 id 找全链，不靠回忆。

**身份**：一 agent 一 token；共用 token 时审计无法归属，必须用 `writes/` 按动作记行（提案 ID + batchId + 命令 + 影响数，不记正文）。token 只放仓库外，`location: "external"`。

### 6.1 收件箱：别人发来的通知怎么接住

发完通告就算“告诉他们了”是错的。接收方要有一个固定的落点和一个固定动作，否则通知只是发给空气。

- **落点**：接收方 `.agent/inbox/`（在 `peers.json` 用 `inbox` 声明）。发送方只写对方的 inbox，不改对方其他文件。
- **文件名**：`YYYY-MM-DD-<sender>-<topic>.md`；头部写 `from / to / id / source / requires_action / deadline`，后面写「改了什么 / 证据 / 回滚 / 要你做什么」。
- **来源必须可查**：`from` 用接收方 `peers.json` 里已登记的 `id`（或 `self`）；`source` 写 `<repo>@<commit 或版本>`。不登记的发送者一律拒收——名字谁都能写，身份边界是「谁有写权限」。
- **接收方开工固定动作**（混在 N1）：列 `.agent/inbox/*.md` → 逐封定级（FYI / 要改 / 要批准）→ 执行或先问 → 在处理记录里写 `ack: <日期> <结果>` → 移到 `.agent/inbox/processed/`。
- **幂等**：同一个 `id` 只执行一次；重复投递 = no-op，ack 里注 `duplicate`。
- **失败有落点**：处理失败进 `.agent/inbox/failed/`（投递/依赖失败，可重试），内容坏进 `.agent/inbox/quarantine/`（不可重试）；两边都不许静默丢，处理完补 `ack` 再移入 `processed/`。
- **人也能发**：`from: human:<名字>` + `source: manual`；不要求 token，但仍过 `to` 与白名单检查。
- **fail-closed**：过期、`from` 不在 `peers`、`source` 缺失、目标不在自己 `owns`、要碰禁区 —— 任一命中就拒绝并写回执说明原因。
- **判据**：doctor C18 报「inbox 未处理 N 封」；处理完的文件必须离开 inbox 根目录。

**单写者豁免（只这一处）**：inbox 是追加式信箱，允许**多个发送方**各写各的消息文件；豁免的是「每个对象一个写者」，不是「一个工作区一个写者」。

| 谁 | 能做什么 | 不能做什么 |
| --- | --- | --- |
| 发送方（可多个） | 新建 `YYYY-MM-DD-<sender>-<topic>.md`；写一次后不再改 | 改/删别人的消息；碰 inbox 以外任何文件；同名覆盖 |
| 接收方（唯一） | 读；在消息末尾追加 `ack:`；把文件移到 `processed/` | 改发送方的正文；不写 ack 就移走 |

- **文件名即 id**：重名时加 `-HHMM` 或 `-2`，不要覆盖；两条消息撞同一 id = 第二封被拒。
- **inbox 不进 git**：`.gitignore` 忽略 `.agent/inbox/`（只保留一个 README）。消息里常有对方的内部细节与本机路径，提交进库等于帮对方泄露。
- **要补充就再发一封**，引用上一封 id；不要回头改已投递的消息（它已经被异步读过了）。


## 7. 产出归档与下游消费

调研/评测这类产出，本仓是 **source of record**，下游（笔记库、汇报）是读者级派生。

- 一次调研一篇：`research/YYYY-MM-DD-<slug>.md`，写完不改历史；主题靠 `topic:` 聚合。
- 每篇必须有：问题 / 结论（采纳·不采纳·边界）/ `sources`（url + title + publisher + accessed）/ 可引用片段（引文与转述分开）/ 落地（改了哪一处，或"不改"+理由）。
- 索引 `research/INDEX.md`：一行一篇 + `共 N 篇`（与文件数一致）+「未归档」清单（做过但找不到来源的，不凭记忆补）。
- 下游只引用不复制：笔记里写「出处：`research/<slug>.md` + 原始 URL」，正文各写各的。
- 边界：归档不进发布包、不整页拷贝原文、不含内部绝对路径与令牌。

判据：`agent_doctor.py` C19。

## 8. 漂移检测与维护（N5）

| 层 | 查什么 | 谁查 |
| --- | --- | --- |
| L1 文档 vs 真源 | `peers.json` 声明版本 vs 对端 `version_from` 实读；副本 hash | C18（自动） |
| L2 契约 vs 运行时 | `ping`/`whoami` 的版本、端口、scopes 与规则是否一致 | 开工握手（人工，贴回执） |
| L3 事实副本 | 缓存/派生数据是否标了 `derived_from`；同一数字两处是否一致 | 项目闸门（读契约面，不读对方私有库） |

节奏：**每周**版本矩阵（每个 `dist`/`repo` 一行：声明 vs 实测）；**每月**孤儿节点、死路径、失效日已过的 `deprecated`、token 与权限复核。

## 9. 反例（都真发生过）

| 现象 | 根因 | 改法 |
| --- | --- | --- |
| 同一件事在库里两条记录 | 挪块 = 删旧+建新没在同一操作内完成 | 语义身份 + 单事务；闸门比自然键 |
| 文档说权限更窄，实际更宽 | 只读文档，没握手 | M2：`whoami` 贴回执 |
| 回退后重复建块 | 两套 id（固定 uuid vs 随机 id） | 单一写路径；旧路径标失效日 |
| 一批操作撤不回去 | 契约缺字段，被迫拆两批 | 契约覆盖整个操作；"一批 = 一步撤销"写进验收 |
| 边界文件与项目规则打架 | 同一规则两处正文 | 一处正文 + 指针；以最近运行配置为准，当轮修 |
| 副本被 runtime 改过没人知道 | 只比版本，不比正文 | `dist` 比 sha256；DIFF 即重装 |

## 10. 检查表

- 开工：`peers.json` 读过；握手输出在案；对端 `git status` 无第二写者；本次只改自己 `owns` 的东西；跨节点时先跑一次矩阵（`peers_matrix.py`）。
- 收尾：回执四段；跨节点引用了同一个 batchId/PR/hash；旧路径日期没到就不删；`inbox/failed/` 与 `quarantine/` 有东西要说明。
- 周检：版本矩阵；未闭合提案；`deprecated` 到期项。
- 月检：孤儿节点；token/权限；归档 INDEX 计数；副本 hash。

## 11. 不做什么

- 不引 Pact Broker / 契约测试框架：单人单机收益不抵维护；只保留"消费者声明依赖 + 版本"这一半。
- 不把 Markdown 里的 claim 当锁：没有强制力，只能当审计线索。
- 不为了"统一"合仓：发布节奏不同的仓合在一起，只会把风险集中。
- 不在两个节点同时维护同一份正文：要共享就发布契约或归档，不复制。
