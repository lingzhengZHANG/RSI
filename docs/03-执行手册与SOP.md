# 03 · 执行手册与 SOP

> 每个阶段做什么、谁做、怎么算完成、日常怎么运转、本机怎么先跑起来。
> 配合 [01-总览与流程图.html](01-总览与流程图.html) 和 [02-关键机制.md](02-关键机制.md) 使用。
> 文中「示例歌手案例」来自 `auto_analysis_demo` 的评测样例（已脱敏），可直接打开验证。

## 五阶段总表

| 阶段 | 目标 | 你要做的 | 团队要做的 | 出口条件 |
|---|---|---|---|---|
| **P0 打通与稳定** | 每天稳定拿到结构化结果 | 定台账字段映射、定严重度规则、抽检 30 条 | 桥接层双写、反馈合并、版本打标、失败重跑 | 连续 3 天全量进台账，字段完整率 >95%，有首个一致率数字 |
| **P1 经验层** | 报告变成可复用经验 | 每周复盘 Top10 cluster、审经验卡 | 经验卡校验器、提取器、签名聚类、反例检索、三层库（**scaffold 已跑通 demo**） | 历史 100 条 ≥50% 能被经验解释，聚类纯度 ≥70% |
| **P2 补丁与回测** | 证明改动有效且不误伤 | 定三集切分与 holdout 权限、审补丁、定泛化差阈值 | 补丁工作台、三集切分、规则+模型双打分、回测三件套 | 首批 5 个补丁有泛化差，至少 1 个被拒 |
| **P3 门禁与灰度** | 安全上线、可回滚 | 定门禁阈值、审 global/domain 改动、组织回滚演练 | 门禁自动化、影子流量、artifact 版本化、发布记录 | 1 次完整闭环 + 1 次回滚演练，线上回退率 <5% |
| **P4 受控自动进化** | 机器提补丁，人把关 | 定抽审比例、管经验配额、看月度总账 | 文本层自动生成、探索式样本调度、经验治理 | 自动补丁采纳率稳定，回退率不升，经验库不膨胀 |

现状：**分析 Agent 已在线上真实运行（P0 的判定侧已完成）；scaffold 已跑通 demo（P1 的骨架侧已完成）。**
P0 剩下的是「台账双写 + 反馈合并」两个桥接函数，P1 剩下的是「接真实脱敏数据 + 人工评估」。

---

# P0 · 打通与稳定

**目标**：music 和 browser 两个域的 badcase 每天稳定分析完，结果结构化落台账，能查、能统计、能追溯版本。

**为什么**：现在 report.json 上链只返回 url，人看完就结束。没有台账，不知道每天多少条、哪类最多、分数变化原因，后面全部卡住。

## 具体步骤

| # | 做什么 | 谁做 | 要点 |
|---|---|---|---|
| 1 | 定 badcase 口径 | 你 + 开发 | 来源：自动评测失败 / 用户反馈 / 人工标记 / 抽样；按 traceid 去重；定全量还是抽样 |
| 2 | 三个版本号打标 | 开发 | 服务写轨迹时写 agent / rubric / model 三个版本，清单、报告、台账保持一致 |
| 3 | 双域隔离 | 开发 | `config/music.json` 与 `config/browser.json` 分开；两域 prompt、skill、rubric 不混用 |
| 4 | 台账双写 | 开发 + 桥接层 | 分析 Agent 入口**不改造**；桥接层调现有入口拿 report.json，按「字段映射表」写一行台账（映射表见 02 第三节） |
| 5 | 严重度分级 | 你定规则 + 分析 Agent 输出 | 安全/资损/隐私/危险操作用规则直接判 S1；其余 rubric 给建议，人工可改并记来源 |
| 6 | 人工抽检 30 条 | 你 | 随机抽 30 条，人工标「最早出错阶段」，算一致率；分歧记入口径争议清单（可用示例歌手案例做对照示例） |
| 7 | 稳定性与失败处理 | 开发 | 单条失败进失败清单可重跑；幂等；超时重试有上限；每日监控处理量/失败量 |
| 8 | 跑通一次完整日流程 | 你 + 开发 | 拉清单 → 调分析 → 写台账 → 合并反馈 → 出当日统计 |

## 台账最小字段

```
record_id, trace_id, domain, skill, created_at, analyzed_at,
versions(agent/rubric/model), failed_stage, stage_findings,
severity, severity_source, cluster_id, report_path, report_url, feedback
```

## 一行台账长什么样（示例歌手案例）

按字段映射表写出来就是这一行（jsonl，一行一条）：

```json
{"record_id":"L-20261215-0001","trace_id":"a1b2c3d4e5f6a7b8","domain":"music","skill":"recommend",
 "created_at":"2026-12-15T10:00:00+08:00","analyzed_at":"2026-12-15T11:30:00+08:00",
 "versions":{"agent":"v1.4.2","rubric":"v2.1.0","model":"model-x-2026-11"},
 "failed_stage":"session_update",
 "stage_findings":{"web_knowledge":"pass","session_context":"pass","plan":"pass","worker":"pass","final":"pass","session_update":"fail","card":"pass"},
 "severity":"S2","severity_source":"rubric",
 "report_path":"results/a1b2c3d4e5f6a7b8/report.json","report_url":"https://obs.example/music/a1b2c3d4e5f6a7b8/report.json",
 "feedback":null}
```

对照检查：`failed_stage` 就是 7 个阶段里唯一 fail 的那个；`severity_source=rubric` 表示是评测建议、人工可改；
同一天重跑两次，`record_id` 不变 → 幂等。

## 验收清单

- [ ] 连续 3 天全量 badcase 都进入台账，无遗漏
- [ ] 台账字段完整率 > 95%
- [ ] 三个版本号在清单、报告、台账一致
- [ ] 同一批重跑两次，记录数不翻倍
- [ ] 单条失败不阻断整批，失败清单可重跑
- [ ] 30 条人工抽检完成，一致率有数字（含示例歌手案例对照）
- [ ] 能按 `domain / failed_stage / severity` 过滤统计
- [ ] 用 demo 示例样例（analysis_result 下的 report）跑通一次端到端写入

## 常见坑

- 只写上链 url 不写台账 → 后面全部卡住
- 版本号只记一个 → 指标一变说不清原因
- 安全类交给模型判严重度 → 模型会漏，必须规则兜底
- 抽检只记对错不记分歧原因 → 下次还会错

---

# P1 · 经验层

**目标**：把每天 100 条报告变成可复用的经验卡，重复模式自动合并，人工只看没见过的。

**为什么**：记录本身不会让系统变好。经验层回答：哪些错误反复出现？触发条件是什么？改哪里？怎么证明有效？

## 具体步骤

| # | 做什么 | 谁做 | 要点 |
|---|---|---|---|
| 1 | 经验卡 schema + 校验器 | 开发 + 你审 | 必填字段缺失拒收；证据必须有 traceid + 锚点 + 原文；反例不足只能停在 candidate |
| 2 | 候选提取器 | 进化 Agent | report.json → candidate；`failed_stage` / `stage_findings` / `root_cause` 规则能取的直接取；需要归纳的字段用小模型输出固定 JSON；失败标 `manual_needed` |
| 3 | 失败签名与聚类 | 进化 Agent | 签名 = `domain|skill|stage|root_cause_type`；根因类型用受控词表（如示例歌手案例的根因映射为 `handoff_loss`）；同签名累加复现次数 |
| 4 | 反例自动检索 | 进化 Agent | 同域、同 skill、同阶段、但通过的样本；至少 2 条；找不到不得升格 |
| 5 | 三层库与检索接口 | 进化 Agent | skill / domain / global 分开；`retrieve(domain, skill, query, top_k)`；prompt 常驻少而精，skill 按检索注入 |
| 6 | 每周复盘 | 你 | 只看「频次 × 严重度」最高的 10 个 cluster；审触发条件、反例、补丁目标；定本周补丁优先级 |
| 7 | 指标统计 | 进化 Agent | 经验命中率、聚类纯度、每周新增可执行经验卡数 |

## 一张经验卡长什么样（示例歌手案例升格后）

```json
{"id":"EXP-MUSIC-SESSION_UPDATE-0001","domain":"music","scope":"skill","skill":"recommend","stage":"session_update",
 "signature":"music|recommend|session_update|handoff_loss",
 "trigger":{"query_type":"歌曲推荐","condition":"多轮会话且上一轮已有 lastAction","exclude":["单轮会话"]},
 "symptom":"上一轮 lastAction 被本轮动作摘要覆盖，多轮上下文丢失",
 "evidence":[{"trace_id":"a1b2c3d4e5f6a7b8","anchor":"session_update.lastAction","quote":"lastAction 被改写为本轮摘要，违反『禁止更新、必须完整保留』"}],
 "root_cause":"session_update 把『仅作参考』的 lastAction 当成本轮要维护的字段",
 "patch_target":{"type":"prompt","file":"references/session-update.md","section":"lastAction 维护规则"},
 "counterexamples":["T-9001","T-9002"],
 "falsifiable_prediction":"多轮样本 session_update 通过率 +10pp，单轮样本不降",
 "support_count":2,"status":"active","created_at":"2026-12-16","ttl_days":90}
```

要点：`support_count=2`（同签名复现两次）且 `counterexamples` 有 2 条，才允许 `active`；
只有 1 条反例或只出现 1 次时，必须停在 `candidate`（scaffold 样例 EXP-MUSIC-PLAN-2530 就是反例不足停在 candidate 的实际例子）。

## 验收清单

- [ ] 历史 100 条 badcase 中 ≥ 50% 能被经验卡解释
- [ ] 聚类纯度 ≥ 70%（人工抽检 30 个 cluster）
- [ ] 连续两周每周产出 ≥ 5 张可执行经验卡
- [ ] 每条 `active` 经验都有触发条件、≥2 条反例、可证伪预测
- [ ] 检索接口能返回 Top-k，prompt 与 skill 注入策略分开

## 常见坑

- 单条直接当经验 → 经验库爆炸
- 没有反例 → 注入后误伤正常样本
- 触发条件写成「回答不好时」这种空话 → 等于没有条件
- embedding 聚类做主键 → 不可解释、不可复现
- 只增不减 → 半年后全是过期经验

---

# 案例演练：示例歌手 badcase 从判定到经验（P0 + P1 手工走一遍）

拿示例样例把 P0 和 P1 串起来，每一步都有「输入 → 动作 → 输出」。约 30 分钟。

| 步 | 动作 | 输入 | 输出 |
|---|---|---|---|
| 1 | 看评测结果 | 打开 `auto_analysis_demo/data/analysis_result/20261215_music_a1b2c3d4e5f6a7b8.json` | conclusion=fail；7 阶段 6 pass 1 fail（session_update）；root_cause：lastAction 被覆盖 |
| 2 | 判严重度 | root_cause 属于功能错误（会话状态丢失） | S2（severity_source=rubric） |
| 3 | 落台账一行 | 按 P0 字段映射表 | 得到上文那行 jsonl 记录（L-20261215-0001） |
| 4 | 提取候选卡 | report.json + 受控词表 | candidate 卡：签名 `music|recommend|session_update|handoff_loss`，support_count=1 |
| 5 | 等复现 | 第二天同签名又出现一条 | support_count=2，进入聚类统计 |
| 6 | 找反例 | 同 skill（recommend）多轮样本中 session_update=pass 的 | ≥2 条（如 T-9001、T-9002） |
| 7 | 升格 + 注入 | 反例齐全 + 复现达标 | status=active → 写入三层库 skill 级 → 检索注入 session_update 的 skill 经验 |
| 8 | 提补丁方向 | 经验卡 patch_target | 改 `references/session-update.md` 的 lastAction 规则（文本层）+ 加正反例 → 走 P2 回测 |

第 8 步就是 RSI 的「自进化」动作：机器给出改哪里，人审完才允许改，改完还要回测（P2）才能上线（P3）。

---

# P2 · 补丁与回测

**目标**：针对高频 cluster 产出候选补丁，并在隔离数据集上证明：有效、不误伤、能泛化。

**为什么**：直接从经验改 prompt，常见结果是改过的好了、别的坏了；dev 涨了、线上没涨；改了表面症状不是根因。

## 具体步骤

| # | 做什么 | 谁做 | 要点 |
|---|---|---|---|
| 1 | 补丁工作台 | 开发 | 支持 prompt 段落 / skill 文本 / workflow 节点；代码只出 PR，人工合并（示例歌手案例的补丁就是 prompt 段落：session-update.md 的 lastAction 规则） |
| 2 | 三集切分 | 开发 + 你定权限 | dev 用来改、val 用来选、holdout 用来放行；按时间 + 意图切；同一会话不能跨集；holdout 修改者不可见 |
| 3 | 规则 + 模型双打分 | 开发 | 规则分硬门槛、可版本化；模型分软信号，裁判与被测不同家族，temperature 0；冲突进仲裁池 |
| 4 | 回测三件套 | 进化 Agent | 目标集（这个 cluster）、回归集（历史通过样本）、反例集（不该被影响的样本） |
| 5 | 计算泛化差 | 进化 Agent | `generalization_ratio = holdout_gain / dev_gain`；同时记回归变化、反例变化 |
| 6 | 判定与拒绝 | 你定阈值 | 泛化差 < 0.6、回归下降、反例误伤、安全新增风险 → 拒绝；被拒也留档写原因 |

## 验收清单

- [ ] 首批 5 个补丁完成回测
- [ ] 每个补丁都有 dev / val / holdout 三个数字和泛化差
- [ ] 至少 1 个补丁被判定拒绝（证明闸门真的会拦）
- [ ] 回归集与反例集纳入每次回测
- [ ] 代码改动只出 PR，没有自动合并

## 常见坑

- 同一批样本上改又验 → 必然过拟合
- 只看目标集不看回归集 → 改好一个坏十个
- holdout 反复看 → 变成 val，失去放行意义
- 裁判和被测同家族 → 裁判偏向自己人
- 规则不可用时当 0 分 → 误判大量样本

---

# P3 · 门禁与灰度

**目标**：通过回测的补丁能安全上线；出问题能快速回滚；上线后能验证当初的预测对不对。

**为什么**：回测是在历史样本上做的，线上是新分布。没有门禁和灰度，一次错误改动可能影响全部用户。

## 门禁矩阵

| 检查项 | 类型 | 说明 |
|---|---|---|
| 目标集提升 | 软 | 目标 cluster 分数上升 |
| holdout 不降 | 硬 | 不低于基线 - 1pp |
| 回归集不降 | 硬 | 历史通过样本不退化 |
| 反例集不误伤 | 硬 | 变化在容差内 |
| 泛化差 ≥ 0.6 | 硬 | 防过拟合 |
| 延迟 p95 ≤ 基线 +10% | 硬 | 性能 |
| 成本 | 软 | 不超预算 |
| 安全合规 | 硬 | 无新增风险 |
| 人工审核 | 硬 | global / domain 级必审 |

硬门槛一票否决；软门槛累计两个不达标也拒绝。

## 灰度流程

```
影子流量（新版本并行跑，不返回给用户）
  → 小流量（如 5%，观察指标）
  → 扩大流量（如 30%）
  → 全量
```

每一级看：成功率、投诉率、延迟、成本、目标 cluster 复发率。任一异常立即停。

## 具体步骤

| # | 做什么 | 谁做 |
|---|---|---|
| 1 | 门禁矩阵自动化 | 开发 |
| 2 | 灰度流程与指标看板 | 开发 |
| 3 | artifact 版本化 + 一键回滚 | 开发 |
| 4 | 回滚演练一次，记录步骤与恢复指标 | 你 + 开发 |
| 5 | 上线后回看 `falsifiable_prediction`：兑现 → `verified`，不兑现 → 回 `need_review` | 你 + 进化 Agent |
| 6 | 发布记录：补丁 ID、经验 ID、门禁结果、灰度指标、审批人、上线时间、回滚版本 | 开发 |

## 验收清单

- [ ] 完成 1 次完整「补丁 → 上线 → 验证」闭环
- [ ] 完成 1 次回滚演练，恢复步骤有记录
- [ ] 线上回退率 < 5%
- [ ] 每次发布都能追溯到经验卡和回测报告
- [ ] global / domain 级改动都经过人工审核

## 常见坑

- 只有阈值没有回滚 → 出问题只能热修
- 灰度只看技术指标不看业务指标 → 延迟正常但用户更不满意
- 上线后不验证预测 → 经验永远停在「以为有效」
- 门禁只设单侧 → 只看新版本涨不涨，不看老样本掉不掉

---

# P4 · 受控自动进化

**目标**：机器自动提出候选补丁，人只做抽审和把关。

**为什么**：到 P3 为止补丁还需要人提、人改、人推；P4 把「从经验到补丁」自动化，但只自动化文本层。

## 具体步骤

| # | 做什么 | 谁做 | 要点 |
|---|---|---|---|
| 1 | 自动生成候选 | 进化 Agent | 输入高频 cluster + 经验卡 + 当前文件；输出候选 diff + 回测报告；**只改文本层**，workflow 和代码只出 PR |
| 2 | 探索式样本调度 | 进化 Agent | 利用 70% 高频 cluster；探索 20% 低覆盖/新意图；随机抽检 10%；按 cluster 设配额 |
| 3 | 人工抽审 | 你 | 初期 100% 抽审；稳定后降到 30%；global 和 workflow 仍 100% 审 |
| 4 | 经验治理 | 进化 Agent + 你 | TTL 复审、零命中降权、冲突仲裁、每月看总账 |
| 5 | 月度复盘 | 你 | 看采纳率、回退率、经验库是否膨胀、有没有新高频 cluster 没覆盖 |

## 验收清单

- [ ] 自动补丁采纳率稳定（连续两月不下降）
- [ ] 线上回退率不高于 P3
- [ ] 经验库条数受控，无膨胀
- [ ] 代码与 workflow 改动仍然只出 PR
- [ ] 探索样本占比与随机抽检比例可配置

## 常见坑

- 一开始就 100% 自动 → 裁判和门禁没经过考验，自动放大噪声
- 只做利用不做探索 → 长尾问题永远不修
- 自动改代码 → 风险不可控，坚持只出 PR
- 抽审比例降得太快 → 先跑稳再降

---

# 日常 SOP

## 每天 15 分钟

1. 看 Top5 cluster（按 `频次 × 严重度` 排序）
2. 处理 S1（安全 / 资损 / 大面积故障），其余不展开
3. 扫一眼自动归档队列，确认没有误归档
4. 有阻塞就在台账标记，不追着人问

## badcase 分流规则

| 情况 | 动作 | 占人力 |
|---|---|---|
| 新 cluster 且 S1 / S2 | 人工深读，当天出结论 | 高 |
| 已知经验命中且 S3 / S4 | 自动归档，只计数 | 无 |
| 同 cluster 累计 ≥ 3 条 | 升级为「待修 cluster」，进周复盘 | 中 |
| 低覆盖意图 / 疑似新意图 | 进探索样本池 | 低 |
| 规则与模型评分冲突 | 进仲裁池，每周抽检 | 低 |

## 每周 60 分钟

1. Top10 cluster 复盘：每个一句话结论，定本周补丁优先级
2. 经验卡评审：新增 / 升格 / 下架
3. 指标过一遍：命中率、聚类纯度、补丁进度、泛化差
4. 随机抽检 20 条：核对自动判定，算与人工的一致率

## 周报模板（5 行）

```
1. 本周 badcase：总量 / Top3 模式
2. 经验库：新增 x 张 / 升格 y 张 / 下架 z 张
3. 补丁：提交 x / 通过 y / 泛化差中位数
4. 指标：命中率 / 一致率 / 复发率
5. 下周决策：需要拍板的 1-3 件事
```

---

# 本机部署进化 Agent（scaffold）

## 安全边界

1. 私人电脑只放**脱敏样本**：query 脱敏、traceid 换假 ID、去掉用户信息和内部地址/token；
2. 真实数据只在公司电脑处理；
3. 对生产数据只读；
4. 不自动改任何线上文件。

## 跑通示例（已实测通过）

```bash
cd project4test/code/scaffold
python3 -m evolution.cli demo
```

实际输出：提取候选经验卡 8 张、聚类 3 组（2 组 active、1 组 candidate）、检索 Top-k 正常、周报写入 `data/report.md`。
依次执行：提取候选经验卡 → 聚类、找反例、判定升格 → 写入 `data/experiences/{skill,domain,global}/` → 检索示例 query → 输出周报。

## 常用命令

```bash
python3 -m evolution.cli extract  --config config.example.json
python3 -m evolution.cli cluster  --config config.example.json
python3 -m evolution.cli retrieve --config config.example.json --domain music --skill playlist_edit --query "歌单续写 30 分钟 轻快"
python3 -m evolution.cli report   --config config.example.json
```

## 换用脱敏数据

复制 `config.example.json` 为 `config.local.json`，把 `reports_dir` / `manifest_path` / `feedback_path` 改成脱敏数据位置，重跑 `extract → cluster → report`。

参考素材：
- 评测样例（已脱敏）：`auto_analysis_demo/data/analysis_result/20261215_music_a1b2c3d4e5f6a7b8.json`（report 结构）
- 轨迹样例（已脱敏）：`auto_analysis_demo/data/traceid/*.json`（7 个阶段的取数产物）
- 流程定义：`auto_analysis_demo/auto_analysis/agents/music-analysis.md`（主 agent 编排说明）

检查三件事：
1. 提取成功率（多少 report 能生成经验卡）；
2. 聚类是否合理（人工看 Top10 cluster）；
3. 检索结果是否相关（给 5 条 query 试）。

## 上线部署路径

| 步骤 | 在哪跑 | 做什么 | 切换条件 |
|---|---|---|---|
| 1 | 你的电脑 | 合成数据跑通 | 单测通过（**已达成**） |
| 2 | 你的电脑 | 真实脱敏数据跑通 | 聚类质量有人工评估（**demo 样例已达成，待接全量脱敏数据**） |
| 3 | 公司测试环境 | 只读试运行，每天出报告不改东西 | 连续稳定、人工确认有用 |
| 4 | 公司部署环境 | 每日分析完自动积累经验，进入人工审核队列 | 有审核与回滚机制 |
| 5 | 公司部署环境 | 接补丁回测与门禁（P2/P3） | 门禁与回滚可靠 |
| 6 | 公司部署环境 | 文本层自动提补丁，人抽审（P4） | 采纳率稳定 |

---

# 联调验收清单

- [ ] 服务端能产出 `manifest`，每行字段齐全，`trace_id` 唯一
- [ ] 三个版本号在清单、报告、台账一致且可追溯
- [ ] 分析 Agent 入口**不改造**：桥接层按 `music,<traceid>` 调现有入口，能拿到 report.json + url
- [ ] 台账写入幂等：同一天重跑两次记录数不翻倍
- [ ] 反馈能按 `trace_id` 合并进台账，没有反馈显示为空而不是报错
- [ ] 单条失败不阻断整批，失败清单可重跑
- [ ] 台账能按 `domain / failed_stage / severity / cluster_id` 过滤统计
- [ ] 本机用合成数据跑通全流程，产物可查（scaffold demo 已通过）
- [ ] 本机用 demo 示例样例（示例歌手案例）走通「report → 台账行 → 候选卡 → 聚类」全链路
