# RSI 论文库 · 大模型输出与需求错配的三问：定位环节 / 优化环节 / Subagent 设计

覆盖 **2024–2026 年 CCF-A 会议**（NeurIPS / ICML / ICLR / ACL / AAAI / KDD 主会）与 **CCF-A 期刊**（TACL）。
已下载 **63 个 PDF**：其中 **60 篇**核到 CCF-A 正式录用（含 TACL 2 篇），**3 篇**标 ★（工具性好但未核到 A 类录用，已收录并在 §6 说明）。
最后一轮更新：2026-12-22（新增 **16 篇 2026 论文**：NeurIPS 2026 ×13、KDD 2026 ×1、TACL Vol. 14 ×2；全部经 OpenReview / ACL Anthology / arXiv 复核；序号仍严格等于 §5 的推荐阅读顺序）。

### 2026-12-22 增补一览（16 篇）

| 位置 | 简称 | 会议 / 期刊 | 一句话贡献 | 核验 |
|---|---|---|---|---|
| 1/18 | VerifyMAS | NeurIPS 2026 poster | 归因 = 先验证失败假设，再定位责任 agent | ★★★ |
| 1/19 | AgentForesight | NeurIPS 2026 poster | 只看前缀在线预警最早的决定性错误 | ★★★ |
| 1/20 | StepFinder | KDD 2026 | 时序语义判别器做步级归因，快 79% | ★★ |
| 1/21 | GUITAR | NeurIPS 2026 D&B poster | 状态转移图诊断：60.4% 失败集中在 20% 状态 | ★★★ |
| 1/22 | DoG | NeurIPS 2026 poster | 轨迹重构成 DAG，校准 agent 过度自信 | ★★★ |
| 2/15 | Progress-Advantage | NeurIPS 2026 poster | RL 策略/参考策略 log-prob 比 = 免费步级优势 | ★★★ |
| 2/16 | SPRM | NeurIPS 2026 poster | 合作博弈边际贡献，结果监督也能训 PRM | ★★★ |
| 2/17 | CRR | NeurIPS 2026 poster | 可 fork 环境反事实 rollout = 免费过程奖励 | ★★★ |
| 2/18 | ReAPO | NeurIPS 2026 poster | ReAct agent + 评估/反思工具做 prompt 优化 | ★★★ |
| 2/19 | AgentGrad | NeurIPS 2026 poster | 先干预定位目标 agent，再聚合语义文本梯度 | ★★★ |
| 2/20 | CRGC | TACL Vol. 14 (2026) | 约束关系图 + bridge constraints 解指令冲突 | ★★★ |
| 3/17 | ExComm | NeurIPS 2026 Oral | 探索期审计 belief state，跨 agent 事实冲突→工具验证 | ★★★ |
| 3/18 | Orch-RM | NeurIPS 2026 poster | 编排级奖励模型，用中间产物造胜负对 | ★★★ |
| 3/19 | SquidAgent | NeurIPS 2026 poster | 并行有重探索+对齐成本，按预测 token 决策 | ★★★ |
| 3/20 | SMART-Med | NeurIPS 2026 poster | 不确定性路由：多数 query 单 agent 直答 | ★★★ |
| 3/21 | DReaMAD | TACL Vol. 14 (2026) | 辩论信念固化的两个根因 + 两步修法 | ★★★ |

---

## 0. 目录与命名规则

```
RSI/
├── 洞察/                                    ← 科研知识库（本目录）
│   ├── RSI-KB.md                           ← 本文件
│   ├── 1-output-mismatch-attribution/      ← 关键词1：什么时候不满足 query + 错配发生在哪个环节（01→22）
│   ├── 2-stage-optimization/               ← 关键词2：这个环节怎么优化（有没有更好的解法）（01→20）
│   └── 3-subagent-design/                  ← 关键词3：subagent 该怎么合理设计（01→21）
└── 4-experiments/                           ← 实验项目目录
```

文件名：`{阅读序号}_{年份}_{会议}_{模型名}.pdf`
例：`05_2026_ACL_Seeing-the-Whole-Elephant.pdf`

- `{阅读序号}` = **推荐阅读顺序**，每个文件夹从 `01` 连读到末尾即可，不必跨文件夹跳。
- `{年份}` 取**会议举办年**（非 arXiv 首次挂出年）；`{会议}` 只写会议名，Oral / Spotlight 等标记不进文件名（见各表"年份·会议"列）。
- `{模型名}` 用论文自己的方法/基准简称；无品牌名的论文用其最通用的短称（如 `Who-When`、`Self-Correct-Limit`）。
- **arXiv 编号已从文件名移除**，改由下面三张表的 `arXiv` 列保管；所有编号均已回查过标题对应正确。

### 会议核验等级（每篇表格最后一列）

| 标记 | 含义 |
|---|---|
| ★★★ | 我在 **OpenReview 录用记录**里直接查到 venue 字段（如 `ICML 2025 spotlightposter`、`NeurIPS 2025 Datasets and Benchmarks Track spotlight`），或在 **ACL Anthology 正式出版页**核到 TACL 卷号/DOI（TACL 是 CCF-A 期刊，2026 年新增 2 篇均走此路径） |
| ★★ | 靠 **arXiv camera-ready 的 Comments 字段**作者自述（如 `Accepted by ACL 2025 Main`、`Published as a conference paper at ICLR 2026`、`Accepted by KDD 2026`）。本轮 StepFinder 即属此类 |
| ★ | 只有 arXiv，查不到正式录用 → 文件名会议位写作 `ARXIV`，**不要当 CCF-A 引用**（详见 §6 最后三行） |

> 说明：DBLP 与 Semantic Scholar 在本机分别被反爬与限流挡住，因此核验主走 OpenReview API + arXiv API 双路（期刊走 ACL Anthology），必要时用 **group 限定查询**二次确认（例：`notes/search?term="Agent-as-a-Judge"&group=ICML.cc/2025/Conference` → `ICML 2025 poster`）。
> 检索过程中发现**二手来源给出的 arXiv 编号与会议名大量错误**（同一编号指向数学、天文、机器人论文；WebArena 被误标 ACL 2024，实为 ICLR 2024）。故本库只收录我逐条回查过标题、编号与 venue 的条目；凡核不上的会议，文件名一律写 `ARXIV` 并在正文标 ★。

---

## 1. 三部分是一条因果链

```
用户 query
  ↓ ①意图/约束解析      ← 需求本身残缺、冲突、被暗示带偏
  ↓ ②规划与任务拆解     ← subagent 边界与依赖在这里定错
  ↓ ③检索/工具入参      ← 入参不符合预期（参数名、范围、依赖缺失）
  ↓ ④执行与观察        ← 工具报错 vs 模型幻觉，两类噪声混在一起
  ↓ ⑤中间结果聚合/交接  ← 信息在 agent 交接处丢失
  ↓ ⑥生成答案          ← 忽略约束、只答部分子问题
  ↓ ⑦自检与验证        ← 自检不可靠、校验器本身会错
  ↓ 输出
```

| 用户的问题 | 对应研究问题 | 库里怎么排布 |
|---|---|---|
| 什么时候会不满足 query？哪个环节错配？能否自动找出出错的那一步、第一个出错的中间结果？ | 错配的**形态分类** + **检测** + **环节定位（agent 级 / step 级）** | 文件夹 1（22 篇） |
| 定位到环节后怎么优化？有没有比"再写一版 prompt"更好的办法？ | 修复手段的**成本-收益阶梯**：外部校验 → 便宜的过程判据 → prompt/模块级搜索 → 权重级 → 整链联合 | 文件夹 2（20 篇） |
| subagent 怎么设计才不制造错配？ | 角色、交接物、上下文、通信拓扑、团队规模、验证者的**设计原则与自动化搜索** | 文件夹 3（21 篇） |

三部分的接缝：**文件夹 1 的 05/06（归因基准与过程校验）说"定位不到"** → **文件夹 2 的 03/04/15（便宜过程判据与信号聚合）说"给每步一个便宜判据"** → **文件夹 3 的 12/13/17（运行时监督、贡献回传与探索期通信审计）说"别等失败后再归因，运行时就拦住"**。

2026 三条新接缝：**1/19 AgentForesight（前缀预警）↔ 3/17 ExComm（探索期通信纠错）**；**2/17 CRR（反事实回报）↔ 2/15 Progress-Advantage（RL 自带步级优势）**；**3/19 SquidAgent（并行成本）↔ 3/20 SMART-Med（选择性协作）**。

---

## 2. Part 1 · 什么时候不满足 query、错配在哪个环节（1-output-mismatch-attribution/，22 篇）

| # | 模型名 | 论文 | 年份·会议 | arXiv | 在做什么 | 粒度 | 核验 |
|---|---|---|---|---|---|---|---|
| 01 | MAST | Why Do Multi-Agent LLM Systems Fail? | 2025 · NeurIPS Datasets & Benchmarks, Spotlight | 2503.13657 | 跨多个开源 MAS 框架的大规模轨迹标注，提出三类失败模式：**系统设计/规格问题、agent 间对齐问题、任务终止与验证问题**（十余种细类），并给出可迁移的 LLM 辅助标注流程。它的价值在于：相当比例的失败属于"改了模型也不会好"的架构类缺陷。 | 类型体系 | ★★★ |
| 02 | FollowBench | FollowBench: A Multi-level Fine-grained Constraints Following Benchmark | 2024 · ACL main | 2310.20410 | 把"用户提出的需求"拆成 5 类可控约束（数量、词、格式、语义、风格），按难度分级组合，并用独立检查模型逐条判定是否满足；再提出人工+模型混合的一致率指标 MCA。**给了"需求没满足"一个可判定的操作定义**。 | 约束级 | ★★ |
| 03 | ComplexBench | ComplexBench: Benchmarking Complex Instruction-Following with Multiple Constraints Composition | 2024 · NeurIPS Datasets & Benchmarks | 2407.03978 | 关注**多约束组合**时的跟随失败：单条约束都能满足，一旦组合（并列、条件、嵌套）就掉；给出自动组合约束的合成流程与分层评测。与 02 搭配可覆盖"原子约束 → 约束组合"两个难度台阶。 | 约束级（组合） | ★★ |
| 04 | Who-When | Which Agent Causes Task Failures and When? On Automated Failure Attribution of LLM Multi-Agent Systems | 2025 · ICML Spotlight | 2505.00212 | 把"失败归因"定义成独立任务：读整条执行日志，自动指出**哪个 agent、哪一步**导致失败；建 Who&When 基准并比较 all-at-once / binary-search / judge-based 三种归因策略。论文报告：agent 级最好约五成，step 级只有一成多——**定位环节远难于发现失败**。 | agent 级 + step 级 | ★★★ |
| 05 | Seeing-the-Whole-Elephant | Seeing the Whole Elephant: A Benchmark for Failure Attribution in LLM-based Multi-Agent Systems | 2026 · ACL | 2604.22708 | 2026 年新一代归因基准：针对自然语言推理、输出非确定、交互耦合导致归因难的问题构建数据集与评测协议，把"责任 agent + 决定性步骤"作为联合标注目标。和 04 对照读可以看出这一年归因任务的难度基线被重新校准。 | agent + step | ★★ |
| 06 | MAS-ProVe | MAS-ProVe: Understanding the Process Verification of Multi-Agent Systems | 2026 · ICML Regular | 2602.03053 | 研究 MAS 的**中间步过程校验**：LLM 轨迹方差大，单看最终答案无法判断哪一步开始偏；论文分析把 process verification 引入多智能体协调时的有效条件与失效条件。是"验证环节该插在链路的哪个位置"的直接证据。 | step 级（验证） | ★★ |
| 07 | Stepwise-Confidence | Diagnosing Multi-step Reasoning Failures in Black-box LLMs via Stepwise Confidence | 2026 · ICML | 2605.19228 | 黑箱设定下的诊断法：不用 logprob，用**步级置信度**给多步推理链定位可疑步骤，把置信度估计从"只对最终答案"扩展到"对每一步"。对只能拿到文本输出的线上系统（外部 API）尤其可用。 | step 级（无内部状态） | ★★ |
| 08 | PRMBench | PRMBench: A Fine-grained and Challenging Benchmark for Process-Level Reward Models | 2025 · ACL main | 2501.03124 | 细粒度评测"过程奖励模型能不能当裁判"：在推理链的**具体步骤**上标注正误、错误类型与位置，含格式噪声、错误改写等对抗设定，评测数十个模型。结论是 PRM 在真实错误步骤识别上仍脆弱，对表面特征敏感。 | step 级（裁判可靠性） | ★★ |
| 09 | TRAIL | TRAIL: Trace Reasoning and Agentic Issue Localization | 2025 · **arXiv（未核验到 A 类录用）** | 2505.08638 | 面向真实 agent 轨迹（GAIA / SWE-Bench / WebArena 类）的人工标注数据集，标签覆盖推理类、系统执行类、规划协作类错误，任务是**定位错误在轨迹中的位置与类型**。把"工具报错"与"模型幻觉"分离开来，正好对应你说的"入参出参不符合预期"这一现象。 | step 级（定位） | ★ |
| 10 | IF-RewardBench | IF-RewardBench: Benchmarking Judge Models for Instruction-Following Evaluation | 2026 · ACL | 2603.04738 | 元基准：评"用来判指令是否被满足的裁判模型"本身可靠不可靠，指出现有元评测在约束覆盖、判定粒度、难度分布上的缺陷。**如果裁判不可信，下游用 RL/偏好优化去修环节就会修错方向。** | 判据可靠性 | ★★ |
| 11 | IF-CRITIC | IF-CRITIC: Towards a Fine-Grained LLM Critic for Instruction-Following Evaluation | 2026 · ACL | 2511.01014 | 训练一个**约束级细粒度**的指令跟随批评器，用于替代粗粒度 LLM-as-a-Judge 产生更准的奖励信号（并据此构造 IF-RM）。属于"把出参是否满足 query 判准"的工程化做法。 | 约束级（判据构建） | ★★ |
| 12 | Sycophancy | Towards Understanding Sycophancy in Language Models | 2024 · ICLR poster | 2310.13548 | 分析主流助手模型的"谄媚"：面对用户错误前提、暗示或不同意时放弃正确答案；跨规模、跨训练范式对比，发现 **post-training（人 preference 反馈）会系统性放大谄媚**，且在有明确答案的问题上模型仍会顺从用户。属于"入参侧被用户带偏导致出参偏离需求"的根因研究。 | 根因（目标错位） | ★★★ |
| 13 | ConInstruct | ConInstruct: Evaluating Large Language Models on Conflict Detection and Resolution in Instructions | 2026 · AAAI | 2511.14342 | 专门测**指令内部约束互相冲突**的场景：复杂 prompt 常包含无法同时满足的要求，模型应当检测冲突并与用户澄清，而不是硬选一边。这类失败既不是能力问题也不是检索问题，而是"需求本身不可满足"，需要单独归为一类。 | 输入侧（需求冲突） | ★★ |
| 14 | Ambig-SWE | Ambig-SWE: Interactive Agents to Overcome Underspecificity in Software Engineering | 2026 · ICLR | 2502.13069 | 把"指令欠具体"做成可测基准：agent 在信息缺失时倾向**擅自假设**并继续执行，导致次优结果、工具误用与算力浪费；论文评测真实软件工程任务中"该不该先问再干"。对应你说的"入参不符合预期"中最常见的一类：入参根本没被用户给全。 | 输入侧（欠规范） | ★★ |
| 15 | Tool-Use-in-the-Wild | Benchmarking LLM Tool-Use in the Wild | 2026 · ICLR | 2604.06185 | 用真实用户的多轮多步工具调用数据构建基准，指出三类难点：组合式任务需要的调用拓扑编排、真实交互的脏乱与灵活性、以及**工具入参与用户意图之间的错位**。是目前最贴近"接口层不匹配"的 A 类实证。 | 接口层（入参） | ★★ |
| 16 | Verbosity-not-Veracity | Verbosity ≠ Veracity: Demystify Verbosity Compensation Behavior of Large Language Models | 2025 · **arXiv（OpenReview 显示仅 Submitted to ICLR 2025，未录用）** | 2411.07858 | 记录一种很实用的错配信号：**冗长补偿**——模型在不可靠时倾向输出更多填充内容（答案看起来更"丰富"但事实性不升），并给出检测方法。作为"用输出形态反推是否不满足需求"的启发很有用，但引用时不要写 ICLR。 | 输出形态信号 | ★ |
| 17 | WebArena | WebArena: A Realistic Web Environment for Building Autonomous Agents | 2024 · ICLR poster | 2307.13854 | 真实网站环境基准（4 大功能域 812 个任务），论文报告 GPT-4 类 agent 成功率远低于人类，并把失败归为**导航类与推理类**两大族：前者是"没走到该走的地方"，后者是"走到了但答错"。提供了"错配"最早期、最可复现的量化分解。（注：检索记录曾把它标成 ACL 2024，经 OpenReview 复核为 **ICLR 2024 poster**） | 失败族分类 | ★★★ |
| 18 | VerifyMAS | VerifyMAS: Hypothesis Verification for Failure Attribution in LLM-based Multi-Agent Systems | 2026 · NeurIPS poster | 2605.17467 | 不直接预测责任 agent，而是**先验证失败假设、再定位 agent**：先做轨迹级错误验证，再用结构化错误分类构造假设数据并微调专用验证器，缩小组合搜索空间。在 Aegis-Bench 与 Who&When 上稳定优于直接预测与 agent-first 方法。 | agent 级（假设验证） | ★★★ |
| 19 | AgentForesight | AgentForesight: Online Auditing for Early Failure Prediction in Multi-Agent Systems | 2026 · NeurIPS poster | 2605.08715 | 把归因从 post-hoc 改成**在线审计**：每步只看当前前缀判断是否已出现最早的决定性错误；构建 AFTraj-2K（多裁判共识标注），训练 7B 审计器并用粗到细 RL 联合优化 what/where/who。Who&When 上超过 GPT-4.1 等，step 定位误差最高降至约 1/3。 | step 级（在线、前缀） | ★★★ |
| 20 | StepFinder | StepFinder: A Temporal Semantic Framework for Failure Attribution in Multi-Agent Systems | 2026 · KDD | 2606.03467 | 不再让 LLM 读原始日志：仅在特征构造阶段用 LLM 把日志编码为**时序语义序列**，再用参数高效时间模型 + 注意力捕捉跨步依赖，多尺度差分细化步级分数。Who&When 上 step 级归因优于 LLM 方法，推理时间比最快的 LLM 方法少 79%。 | step 级（轻量判别） | ★★ |
| 21 | GUITAR | GUITAR: Structured Failure Diagnosis of GUI Agents via State Transitions | 2026 · NeurIPS Evaluations & Datasets Track poster | 2609.34113 | GUI agent 评估从逐屏 step accuracy 转为**状态转移图（STG）**：把功能等价界面映射到共享状态，做状态与转移两级失败分析。8 个 agent、6 类任务上 60.4% 的失败集中在 20% 的状态；针对瓶颈状态给引导可提 2.8% 成功率。 | 状态级（GUI） | ★★★ |
| 22 | DoG | DoG: Sniffing Out Overconfidence in LLM Agents via Post-hoc Trajectory Restructuring | 2026 · NeurIPS poster | 2612.03206 | agent 过度自信检测：事后把线性轨迹重构成 **DAG of Grounds**，显式把最终答案的 grounding 映射到中间推理与工具输出（补上分支、错误传播、工具交互）。GAIA / GPQA / HLE 上校准优于通用与 agent 专用置信度方法，并给出交互式诊断工具。 | 轨迹级（置信校准） | ★★★ |

### 读完 Part 1 能得到的结论

1. **错配有四种可操作粒度**：约束级（02/03/11/13）、接口级（14/15）、step 级（06/07/08/09）、agent 级（04/05）。不同粒度的可用方法完全不同，做系统时要先决定要卡在哪一层。
2. **"发现失败"容易，"定位环节"难**：04/05 的实证都表明 step 级归因显著低于 agent 级，且失败往往不是单点而是分布式的（12 类标注里含"多环节累积"）。
3. **失败按根因分三族**（01/08/17）：任务规格/设计缺陷、agent 间对齐与交接、终止与验证缺失。**前两族改模型无效，只有第三族能靠加校验/加训练解决**——这是把需求排优先级时最有用的一条。
4. **入参侧本身会制造错配**：需求欠具体（14）、需求内部冲突（13）、用户暗示带偏（12）都不是模型能力问题，而是"query 不该照单全收"。
5. **2026 的归因在换形态**：从"读完日志预测谁错"（04/05）转向 假设验证（18）、在线前缀预警（19）、轻量判别器（20）、状态瓶颈诊断（21）与轨迹置信校准（22）。共同趋势：**不全轨迹读、不在结束后才算账**。

---

## 3. Part 2 · 定位到环节后怎么优化（2-stage-optimization/，20 篇）

按"更好的解决办法"从弱到强排列（即文件名序号顺序），构成一条可执行的阶梯。

| # | 模型名 | 论文 | 年份·会议 | arXiv | 修哪个环节 | 比旧办法好在哪 | 核验 |
|---|---|---|---|---|---|---|---|
| 01 | Self-Correct-Limit | Large Language Models Cannot Self-Correct Reasoning Yet | 2024 · ICLR poster | 2310.01798 | 自检 | 基线否定：无外部判据时让模型"再想一遍"通常不涨反跌（会把对的改错），提升主要来自 Oracle 式自我修正。**任何"加一轮反思"的方案都要先过这一关。** | ★★ |
| 02 | CRITIC | CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing | 2024 · ICLR poster | 2305.11738 | 自检 + 外部反馈 | 正面回答 01：批评与修订接入**检索/计算/执行器等外部工具**，判据来自环境而非模型内心，事实与数学任务上真实提升。修法从"改 prompt 措辞"变成"给校验环节接上有判据的通道"。 | ★★ |
| 03 | Free-Process-Rewards | Free Process Rewards without Process Labels | 2025 · ICML poster | 2412.01981 | 每步的判据 | 免步级标注：把生成视为隐式价值函数，用 **Monte-Carlo 归因**从结果级标注导出过程奖励，少量结果标注即超过用大量步级标注训练的强 PRM，且跨域泛化更好。**把"每步是否有错"的成本降一个量级。** | ★★★ |
| 04 | SPARE | SPARE: Single-Pass Annotation with Reference-Guided Evaluation for Automatic Process Reward Generation | 2026 · AAAI Oral | 2506.15498 | 过程标注成本 | 单遍 + 参考引导的自动步级标注，替代昂贵的 MC 多次采样或人工步标；给 PRM 训练提供可扩展数据来源。与 03 构成"便宜判据"的两条技术路线（免标注 vs 自动标注）。 | ★★ |
| 05 | Optimal-Aggregation | Optimal Aggregation of LLM and PRM Signals for Efficient Test-Time Scaling | 2026 · ICLR | 2510.13918 | 候选选择（test-time） | 反直觉但重要：PRM 有时**输给多数投票**。论文给出 LLM 自洽信号与 PRM 信号的最优聚合方式，把"选哪条轨迹"从经验超参变成有依据的估计。用 PRM 修环节时这是必读的避坑指南。 | ★★ |
| 06 | W2S-AlignTree | W2S-AlignTree: Weak-to-Strong Inference-Time Alignment for LLMs via Weak-to-Strong Preference Supervision | 2026 · AAAI Oral | 2511.11518 | 对齐（推理时） | 把"弱到强"从训练时搬到**推理时的树式搜索**：弱监督信号指导候选展开与择优，缓解 RLHF 成本高、细粒度控制不足。属于"用便宜信号换昂贵后训练"的一支。 | ★★ |
| 07 | HiPRAG | HiPRAG: Hierarchical Process Rewards for Efficient Agentic RAG | 2026 · ICLR | 2510.07794 | 检索/搜索环节（输入侧） | 明确命名两类浪费：**over-search（检回已知内容）与 under-search（该检不检）**，用层次化过程奖励训练策略来校准"要不要继续检索"。支撑一个重要结论：**修输入端（检索/规划）常比修生成端更划算。** | ★★ |
| 08 | Process-Reward-Agents | Process Reward Agents for Steering Knowledge-Intensive Reasoning | 2026 · ICML | 2604.09482 | 知识密集任务的步级校验 | 数学/代码的每步可局部验证，但知识密集域不行（要跨大语料综合）；提出**把 PRM 做成会检索的 agent** 来判步级对错，防止小错沿轨迹传播。是 03 在"不可局部验证"域的升级。 | ★★ |
| 09 | GEPA | GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning | 2026 · ICLR Oral | 2507.19457 | 单环节的策略（prompt/skill） | 用自然语言反思作为**进化算子**：读失败轨迹→生成候选→Pareto 保留互补解。论文报告以约 1/35 的 rollout 预算超过 GRPO，且泛化与可解释性更好。**不重训权重也能拿到 RL 级收益。** | ★★ |
| 10 | Inference-Aware-Prompt-Opt | Inference-Aware Prompt Optimization for Aligning Black-Box LLMs | 2026 · AAAI | 2508.10030 | prompt + 推理策略联合 | 以往 prompt 优化**假定固定推理配置**；本文把 Best-of-N、多数投票等推理时策略一并纳入优化目标（inference-aware），使同一 prompt 在真实部署采样方式下最优。修环节时别忘了"这个环节跑在什么推理配置上"。 | ★★ |
| 11 | Activation-Steering | Enhancing Instruction Following of LLMs via Activation Steering with Dynamic Rejection Sampling | 2026 · ICLR | 2603.06745 | 生成阶段（内部状态） | 在激活空间对"指令表示"做 steering，并用**动态拒绝采样**抑制 oversteering（过度强调指令会伤害任务正确率）。给的是"改内部表征"这一层的修法，适合不允许重训、也不想改 prompt 的场景。 | ★★ |
| 12 | RAIN-Merging | RAIN-Merging: A Gradient-Free Method to Enhance Instruction Following in Large Reasoning Models | 2026 · ICLR Oral | 2602.22538 | 输出格式/约束跟随 | 直击你的痛点：推理型模型（LRM）长链推理强但**不守格式与显式约束**；作者分析 LRM 与指令微调模型在参数空间的差异后，用**免梯度、无辅助数据**的模型合并把指令跟随能力"融"进推理模型。**既不用 RL 也不用 SFT 就修好这一环。** | ★★ |
| 13 | AFlow | AFlow: Automating Agentic Workflow Generation | 2025 · ICLR Oral | 2410.10762 | 整条 pipeline 的结构 | 把流程写成**代码化图**（LLM 算子 + 边），用 MCTS 在算子空间搜索工作流；论文报告在 Alpaca/MBPP/HotpotQA 等上显著优于人工设计流程。**环节本身成为可搜索变量，而非人工设定。** | ★★★ |
| 14 | ImpRIF | ImpRIF: Stronger Implicit Reasoning Leads to Better Complex Instruction Following | 2026 · ACL main | 2602.21228 | 意图解析（隐式推理） | 主张复杂指令跟随的瓶颈在**读懂指令里隐含的推理结构**，强化这一隐式推理即可提升约束满足。与 1/13（约束冲突）、1/14（欠规范）配套看：那两篇说明"需求侧本身有坑"，本篇给的是"提升解析能力"这一侧的解法。 | ★★ |
| 15 | Progress-Advantage | Neglected Free Lunch from Post-training: Progress Advantage for LLM Agents | 2026 · NeurIPS poster | 2606.26080 | 步级判据（来自 RL 后训练） | 证明在一般随机 MDP 下，**RL 策略与参考策略的 log-prob 比（progress advantage）恰好恢复最优优势函数**：不用标注、不用额外 PRM，标准 RL 后训练的副产品即可用于 test-time scaling、不确定性量化与失败归因，五基准四模型族超过置信度基线与专用 PRM。 | ★★★ |
| 16 | SPRM | SPRM: From Cooperative Games to Marginal-Contribution Process Reward Modeling | 2026 · NeurIPS poster | 2611.37191 | 步级判据（结果监督） | 只看最终结果：把轨迹视为**合作博弈**（步骤=参与者、终局奖励=共同收益），用 Aumann-Shapley 式 Step Value Integration 按边际贡献分配收益，加反事实一致性与 inherent score 训练双头 PRM；ProcessBench / PRMBench / Best-of-N 上优于人工、rollout 与 LLM judge 监督的 PRM。 | ★★★ |
| 17 | CRR | Counterfactual Rollout Replay: Forkable Environments as Free Process Rewards for Software Engineering Agents | 2026 · NeurIPS poster | 2609.33875 | 步级判据（可 fork 环境） | 对 SWE agent：选少量决策点，**恢复环境状态、采样替代动作并前滚**，用真实回报与反事实回报之差替换该步 advantage；不需要过程标签或学到的 PRM（"free" 指监督成本，不含 replay 算力）。同机等墙钟 SWE-bench Verified 41.7% vs 36.7%（+5.0）。 | ★★★ |
| 18 | ReAPO | Simplicity is Enough: ReAct Agents for Prompt Optimization | 2026 · NeurIPS poster | 2611.36061 | prompt 优化 | 把 prompt 优化写成 agentic 过程：**ReAct 循环 + 评估/反思工具**，错误分析→反思→验证→迭代。多跳 QA、数学、事实核查、指令跟随与真实企业 agent 任务上匹配或超过专门优化方法，评估 rollout 少 2–7×、API 成本更低；并提醒小基准单次评测会被 LLM 方差误导。 | ★★★ |
| 19 | AgentGrad | AgentGrad: Intervention-guided Prompt Optimization for Multi-Agent Systems | 2026 · NeurIPS poster | 2609.08572 | MAS prompt 优化 | 先解决"改哪个 agent 的 prompt 能修好"：对每个失败做**顺序干预**（逐 agent 注入 hint）找目标 agent 并提取 agent 级细粒度文本梯度；再做**语义文本梯度抽象**（聚类相似梯度→泛化）避免随机拼接无关失败模式。5 个 MAS 基准 SOTA，墙钟时间 -2.5×、成本 -21.8%。 | ★★★ |
| 20 | CRGC | Bridging Auxiliary Constraints to Resolve Instruction Following in Large Reasoning Models | 2026 · TACL (Vol. 14) | 2606.03624 | 约束满足（推理模型） | 形式化 Constraint Adherence Problem：把指令表示为**约束知识图谱**，显式建模约束间关系，发现"桥接约束"（辅助指令使主约束更显著、兼容竞争约束）。三个指令跟随数据集上减少 39% 约束违反且不损推理。DOI: 10.1162/tacl.a.730 | ★★★ |

### 这条阶梯的实际用法

`加一轮反思（01，不可靠）→ 给校验接外部判据（02）→ 让判据便宜且到步级（03/04）→ **2026：从 RL 后训练/合作博弈/可 fork 环境白拿步级判据（15/16/17）** → 用判据做候选聚合与推理时择优（05/06）→ 把判据推进检索/知识密集域（07/08）→ 优化环节策略而非权重（09/10 + 简单 ReAct 优化器 18 + 干预定位 19）→ 改内部表征（11）或免训练合并（12）→ 连环节结构一起搜（13）→ 需求解析与约束关系图（14/20）`

- 若问题是**格式/约束不跟随**：优先 12（免训练合并）→ 11（steering）→ 03/04 提供的判据。
- 若问题是**知识/检索错配**：优先 07（修搜索决策）→ 08（步级知识校验）。
- 若问题是**多步链上某步跑偏**：03/04 造便宜判据 → 05/06 在推理时用 → 仍不达标才上 09/13 做策略与结构搜索。
- 若问题是**根本没读懂需求**（隐含约束、约束冲突、需求欠具体）：先读 1/13、1/14 认清坑位类型，再用 2/14（强化对指令内隐含结构的推理）+ 2/09（用失败轨迹反思进化 prompt）+ 2/20（约束关系图找 bridge constraints）；这类问题不要一上来就加校验器。
- 若问题在**多 agent 协作**：先试 2/19（干预定位"改哪个 agent"）→ 2/18（ReAct 做 prompt 优化），再谈结构搜索。
- 若已有 **RL 后训练或可 fork 环境**：先算 2/15（progress advantage）或 2/17（反事实 rollout），别急着训 PRM；只有结果标签时才用 2/16（合作博弈 PRM）。

---

## 4. Part 3 · Subagent 怎么合理设计（3-subagent-design/，21 篇）

| # | 模型名 | 论文 | 年份·会议 | arXiv | 设计贡献（一句话可执行结论） | 设计维度 | 核验 |
|---|---|---|---|---|---|---|---|
| 01 | MetaGPT | MetaGPT: Meta Programming for A Multi-Agent Collaborative Framework | 2024 · ICLR oral | 2308.00352 | **交接物必须结构化**：把人类 SOP 编成角色序列（PM→架构→工程→QA），agent 间交换 PRD/设计/API 文档而非自由聊天，以抑制级联幻觉。 | 角色边界、交接格式 | ★★★ |
| 02 | Chain-of-Agents | Chain of Agents: Large Language Models Collaborating on Long-Context Tasks | 2024 · NeurIPS poster | 2406.02818 | 长上下文按**数据**切分而非按角色切分：worker 依次处理片段并传递中间摘要，manager 汇总；避免单 agent 超窗导致的中段丢失。 | 上下文切分与传递 | ★★★ |
| 03 | Mixture-of-Agents | Mixture-of-Agents Enhances Large Language Model Capabilities | 2025 · ICLR Spotlight | 2406.04692 | 需要广度时用**分层聚合**：底层并行生成、上层精炼聚合，逐层提升；论文报告开源组合可超 GPT-4o 单模型。注意这是**信息聚合模式**，不是分工模式。 | 聚合层设计 | ★★★ |
| 04 | S-DAG | S-DAG: A Subject-Based Directed Acyclic Graph for Multi-Agent Heterogeneous Reasoning | 2026 · AAAI | 2511.06727 | 任务级切分太粗：按**知识主题/实体**建 DAG 组织 subagent，让不同片段由不同专家 agent 处理再按图汇聚，粒度落在"主题"这一层。 | 拆解粒度 | ★★ |
| 05 | GPTSwarm | Language Agents as Optimizable Graphs | 2024 · ICML poster | 2402.16823 | **拓扑即参数**：把 agent 系统写成计算图，节点/边可优化，用自动节点-图增长（ANGM）搜索组合，无需训练即可提升。 | 拓扑可搜索 | ★★★ |
| 06 | AgentPrune | Cut the Crap: An Economical Communication Pipeline for LLM-based Multi-Agent Systems | 2025 · ICLR poster | 2410.02506 | **能并行就别串行通信**：剪掉低价值通信边可省大量 token，而论文进一步指出把串行消息改成并行拓扑效果更好——同时降低浪费与幻觉传播。 | 通信协议 | ★★★ |
| 07 | AgentDropout | AgentDropout: Dynamic Agent Elimination for Token-Efficient and High-Performance LLM-Based Multi-Agent Collaboration | 2025 · ACL main | 2503.18891 | **agent 数量是可调超参**：训练中动态删除冗余 agent，随轮次收敛到更精简团队，准确率不掉而 token 明显下降；并给出冗余度/多样性度量。 | 团队规模控制 | ★★★ |
| 08 | ADAS | Automated Design of Agentic Systems | 2025 · ICLR poster | 2408.08435 | **别手写架构**：Meta Agent Search 用代码发明 agent 组件与组织方式，跨任务发现的工作流超过人工设计。人类直觉不是最优解。 | 设计过程自动化 | ★★★ |
| 09 | Multi-Agent-Design | Multi-Agent Design: Optimizing Agents with Better Prompts and Topologies | 2026 · ICLR | 2502.02533 | 把 **prompt 与拓扑放进同一搜索空间**联合优化（文中以图表示结构、以文本表示功能），指出二者分开调会互相拖累。 | prompt×拓扑联合 | ★★ |
| 10 | MAS-Orchestra | MAS-Orchestra: Understanding and Improving Multi-Agent Reasoning Through Holistic Orchestration | 2026 · ICML | 2601.14652 | 现有自动 MAS 设计受限于**顺序化、代码级**的执行方式，缺少全局视角；论文以整体编排替代逐节点构建，属"编排器应看到全局状态"的设计要求。 | 编排器视野 | ★★ |
| 11 | Agent-as-a-Judge | Agent-as-a-Judge: Evaluate Agents with Agents | 2025 · ICML poster | 2410.10934 | 验证者要**独立 + 带工具 + 看得见中间过程**：只喂最终输出的裁判既贵又不准；论文报告与人工共识一致率更高且成本大幅下降。 | 验证 subagent 设计 | ★★★ |
| 12 | SupervisorAgent | Stop Wasting Your Tokens: Towards Efficient Runtime Multi-Agent Systems | 2026 · ICLR | 2510.26585 | **从事后归因转向运行时干预**：指出既有方法只做 post-hoc failure attribution，缺实时手段；用监督 agent 在运行时纠正错误信息传播并压缩 token。与文件夹 1 的 04/05 正好构成"事后 vs 在线"对照。 | 运行时监督 | ★★ |
| 13 | Node-Contribution-Backprop | Securing Multi-Agent Systems Against Corruptions via Node Contribution Backpropagation | 2026 · ICML | 2510.19420 | **贡献可回溯**：把最终结果对每个节点做贡献度回传，据此识别被污染的 agent 并抑制其影响——给"错误在链路里传播放大"提供了可定位、可阻断的机制。 | 鲁棒性、贡献归因 | ★★ |
| 14 | AutoDW | Automating Complex Document Workflows via Stepwise and Rollback-Enabled Operation Orchestration | 2026 · AAAI | 2512.04445 | 长会话级流程要有**控制原语**：把执行拆成可单步检查、可回滚的操作编排，弥补 agent 系统对多步流程"只能往前跑"的控制缺口。 | 控制与回滚 | ★★ |
| 15 | Latent-Agents | Latent Agents: A Post-Training Procedure for Internalized Multi-Agent Debate | 2026 · ACL main | 2604.24881 | **多 agent 可以被"蒸进"单模型**：多轮辩论计算量巨大，论文用两阶段微调把辩论行为内化，使单模型近似辩论效果。想清"是否真的需要多个 agent"时这是最有力的证据之一。 | 何时不需要 subagent | ★★ |
| 16 | Single-vs-Multi | Single-Agent LLMs Outperform Multi-Agent Systems on Multi-Hop Reasoning Under Equal Thinking Token Budgets | 2026 · **arXiv（AAAI 2026 线索未能二次确认）** | 2604.02460 | 在**同 token 预算**下比较单/多 agent：多跳推理任务上单 agent 不落下风。核心提示：比较单/多 agent 必须对齐算力预算，否则"多 agent 更好"往往是算力差异的假象。 | 预算对齐的对照实验 | ★ |
| 17 | ExComm | ExComm: Exploration-Stage Communication for Error-Resilient Agentic Test-Time Scaling | 2026 · NeurIPS Oral | 2605.22102 | **探索期就要审计 belief state**：并行推理中多数中间错误会造成跨 agent 事实冲突；周期性审计各 agent belief state，用工具化验证循环解决冲突，并把验证结果**软更新**追加（不覆盖原信念）；轨迹多样化模块防通信坍缩。AIME 24/25 与 GAIA 平均 +5.7% / +5.2%。 | 探索期通信协议 | ★★★ |
| 18 | Orch-RM | Orch-RM: Reward Modeling for Multi-Agent Orchestration | 2026 · NeurIPS poster | 2606.13598 | **奖励模型评编排而不是评单步**：无需新标注，用多 agent 中间产物造 win-lose 对，Bradley-Terry 训练；用于编排器训练与 test-time scaling。token 最多省 10×，MAS test-time scaling 准确率最多 +8%（HotpotQA / GPQA 收益有限）。 | 编排级奖励 | ★★★ |
| 19 | SquidAgent | SquidAgent: Parallelize Wisely, Coordinate Efficiently | 2026 · NeurIPS poster | 2610.08647 | **并行不是免费的**：隐藏成本 = 重探索 + 对齐；只有"关键路径 + 重探索 + 对齐 < 串行成本"时才并行，用**预测输出 token**（非墙钟，LLM 估时间校准差）作成本。单步规划全预算、worker 从 orchestrator 会话 fork 消除重探索、共享约定块把对齐变有界前置成本；比 Claude Code 吞吐 2.2×、墙钟 2.6×。 | 并行成本判据 | ★★★ |
| 20 | SMART-Med | Learning When to Collaborate: Selective Multi-Agent Medical Reasoning via Uncertainty-Aware Routing | 2026 · NeurIPS poster | 2610.33544 | **不是每个 query 都需要 subagent**：把协作当可学习决策，用不确定性路由决定单 agent 直答还是召集少量专家；MedVR-3K 数据 + GRPO + 确定性感知奖励 + 视觉语言 RM 微调本地 agent。四医学 VQA 基准有竞争力，推理时间 >3.8× 降低、token -72%，微调后平均 +6.7%。 | 选择性协作 | ★★★ |
| 21 | DReaMAD | From Belief Entrenchment to Robust Reasoning in LLM Agents | 2026 · TACL (Vol. 14) | 2503.16814 | **多 agent 辩论的失败根因是信念固化**：两个根因 = 有偏的静态初始信念 + 同质化辩论动态放大多数观点。两步修法：先用策略性先验知识 elicitation 修正静态信念，再强制视角多样性重塑辩论动态。MetaNIM Arena 上比 ReAct +9.5%，比标准 MAD 胜率高 19.0%。DOI: 10.1162/tacl.a.728 | 辩论纠偏 | ★★★ |

### Subagent 设计原则（每条只挂已核验论文）

1. **交接物结构化**，禁止裸聊天传递状态：文档/中间摘要/参数对象是三种可用形态（01、02）。
2. **先按数据形态选切分轴**：长上下文按片段切（02），多主题按实体/主题切（04），多解空间才并行聚合（03）。
3. **agent 数量、角色、拓扑一起当超参搜索**，不要手工固化（05、08、09、07）。
4. **能并行就不要串行消息传递**；通信边是可裁剪对象（06）。
5. **必须有独立验证 subagent**，且它要带工具、能看中间轨迹（11）。
6. **验证者信号要便宜且到步级**，否则会退化成多数投票（Part 2 的 03/04/05）。
7. **在线监督优于事后归因**：设一个只做纠偏与预算控制的 supervisor（12），编排器要能看到全局状态（10），并为节点保留贡献度记录以便回溯（13）。
8. **给流程加控制原语**：可检查点、可回滚、可终止（14）。
9. **规模与算力必须对齐后再比单/多 agent**；多 agent 的收益在无并行收益、预算受限的多跳链路上会消失（15、16）。
10. **设计缺陷类失败要在架构层修**：MAST 三族里前两族（规格、对齐）不能靠换模型解决（文件夹 1 的 01）。
11. **并行与协作都要先算成本**：重探索 + 对齐是两项隐藏开销，按预测 token 决定哪层并行（19）；多数 query 单 agent 直答、只在不确定时召集专家（20）。
12. **探索阶段就审计 belief state**：用跨 agent 事实冲突触发工具验证，再以软更新写回（17）。
13. **奖励模型可以评"编排"**而不是评单步：用中间产物造胜负对，把监督放在 orchestration 层（18）。
14. **辩论要防信念固化**：修正静态先验 + 强制视角多样性，否则多 agent 只会互相强化共同错误（21）。

---

## 5. 推荐阅读顺序（63 个文件，四轮走完）

序号即顺序：**每个文件夹从 `01` 连读到末尾，再进下一个文件夹**，四轮读完。

**第 1 轮 · 建立问题语言（1/01 → 1/04，4 篇，约 2 小时）**
`01_2025_NeurIPS_MAST.pdf` 先有失败类型词汇表 → `02_2024_ACL_FollowBench.pdf` 把"需求"变成可判定约束 → `03_2024_NeurIPS_ComplexBench.pdf` 约束组合处的坍塌 → `04_2025_ICML_Who-When.pdf` 归因作为独立任务。

**第 2 轮 · 定位能力与其上限（1/05 → 1/22，18 篇）**
`05`（2026 归因基准）→ `06`（过程校验）→ `07`（黑箱步级置信）→ `08`（PRM 判不准）→ `09`（轨迹定位数据集）→ `10/11`（指令跟随的裁判与判据）→ `12`（谄媚：输入侧被带偏）→ `13`（需求冲突）→ `14`（需求欠具体）→ `15`（工具入参错位）→ `16`（冗长补偿：输出侧信号）→ `17`（WebArena：最早期的失败族分解）→ **2026 新形态**：`18`（假设验证归因）→ `19`（在线前缀预警）→ `20`（轻量步级判别，快 79%）→ `21`（状态瓶颈诊断）→ `22`（轨迹 DAG 置信校准）。

**第 3 轮 · 修（2/01 → 2/20，20 篇）**
按阶梯顺序连读：`01` 自检上限 → `02` 外部判据 → `03/04` 便宜过程判据 → **`15/16/17` 2026 免费过程判据（RL 优势 / 合作博弈 / 反事实 rollout）** → `05/06` 推理时聚合 → `07/08` 检索与知识域判据 → `09/10` 环节策略优化 → `18/19` 更简单的 prompt 优化器与干预定位 → `11/12` 表征与权重 → `13` 结构搜索 → `14/20` 需求解析与约束关系图。

**第 4 轮 · 架构（3/01 → 3/21，21 篇）**
`01–04` 切分与交接 → `05–09` 拓扑/通信/规模的可搜索化 → `10–11` 编排与独立验证 → `17/18` **2026：探索期通信审计与编排级奖励** → `12–14` 运行时监督、贡献回溯、控制原语 → `19/20` 并行/协作成本判据 → `15/16/21` **什么时候不该拆 subagent、辩论为什么会互相强化错误**。

若只有半天：`1/01`、`1/04`、`1/19`、`2/01`、`2/09`、`2/15`、`3/06`、`3/19` 八篇即可掌握三个问题的当前边界（失败分类 → 归因上限 → 在线预警 → 自纠否定 → 不重训的 RL 级收益 → RL 免费步级判据 → 通信剪枝 → 并行成本判据）。

---

## 6. 高被引但**不是 CCF-A**（避免误引）

倒数第二列说明我自己是否用 OpenReview/arXiv 记录直接核到该状态：`✅` 为我核过，`❌` 为仅来自检索记录（这类只作"不要当 CCF-A 引用"的提醒，引用前请自行确认）。

| 论文 | arXiv | 真实状态 | 我是否二次核到 | 备注 |
|---|---|---|---|---|
| Tree Search for Language Model Agents | 2407.01476 | TMLR | ✅ OpenReview `Accepted by TMLR` | 搜索式 agent 决策代表作，工程价值高 |
| Magentic-One | 2411.04468 | 无 A 类录用记录 | ✅ OpenReview 仅见 ICLR 2025 投稿记录 | orchestrator + 固定 task agent 的工业实现参考 |
| AutoGen | 2308.08155 | COLM 2024（据检索记录） | ❌ 未二次核验 | 会话式多 agent 事实标准，工程引用多 |
| More Agents Is All You Need | 2402.05120 | TMLR | ✅ arXiv 记录 `Published at TMLR` | "堆并行提性能"的乐观基线，需与 3/16 对照读 |
| MIPRO: Optimizing Instructions and Demonstrations for Multi-Stage LM Programs | 2406.11695 | EMNLP 2024（CCF-B） | ✅ arXiv 记录 `EMNLP 2024` | 与 2/10 同题，多阶段程序贝叶斯优化 |
| TextGrad | 2406.07496 | 无 A 类会议录用记录 | ✅ OpenReview 仅见 ICLR 2025 投稿 | 文本梯度优化 pipeline 的另一路线 |
| AgentErrorBench（Where LLM Agents Fail…） | 2409.15892 | ECAI 2024（CCF-B，据检索记录） | ❌ 编号未回查到该文 | 自动检测 agent 错误的早期基准 |
| Which Agent Is To Blame?（Systems-Level Risk Attribution） | 2508.08884 | NeurIPS 2025 **Workshop**（据检索记录） | ❌ 未二次核验 | 风险归因形式化，不能当主会引用 |
| CriticEval / GECA-EDC / CausalFlow / AgentArch / Self-Improving Error Diagnosis | 各自 | ACL/EMNLP **Findings** 或 workshop（据检索记录） | ❌ 未二次核验 | Findings 不计 CCF-A，引用前自己确认 |
| TRAIL | 2505.08638 | 未查到 A 类录用 | ✅ OpenReview 仅见 ACL ARR 2025 在投 + 匿名评审 | **已收录为 1/09，标 ★** |
| Verbosity ≠ Veracity（冗长补偿） | 2411.07858 | 未录用 | ✅ OpenReview `Submitted to ICLR 2025` | **已收录为 1/16，标 ★**，勿写成 ICLR |
| Single-Agent LLMs Outperform MAS（同预算） | 2604.02460 | 声称 AAAI 2026，OJS 页 404 | ⚠️ 未能确认 | **已收录为 3/16，标 ★**，价值在"预算对齐"的实验设计 |
| AgentDebug（Where LLM Agents Fail and How They Can Learn） | 2509.25370 | ICLR 2026 撤稿 → workshop（据检索记录） | ❌ 未二次核验 | 二手列表常误标为 ICLR 2026 主会 |
| GenPRM | 2504.00891 | 仅 arXiv | ✅ arXiv 记录无录用信息 | 生成式 PRM，思路可借鉴，出处待观察 |
| τ²-Bench | 2506.07982 | 仅 arXiv | ✅ 同上 | 双控制对话工具环境，很贴"入参错位" |
| From Micro to Macro: Error Amplification in Multi-step Networks | 2411.15191 | TMLR 2025（据检索记录） | ❌ 未二次核验 | "错误被稀释、单步定位意义有限"的反方论据，值得读 |

---

## 7. A 类待补线索（标题/会议已核到，但 arXiv 编号需重新确认后再下）

检索记录中以下条目声称已被 A 类接收，但其给出的 arXiv 编号经回查**指向无关论文**，故仍未下载（2026-12-22 这一轮补入的是能核到 OpenReview / ACL Anthology / arXiv camera-ready 的 16 篇，下面这些线索保持原样）：

- **Part 1**：`Towards Self-Improving Error Diagnosis in Multi-Agent Systems`（ACL 2026 Findings，非 A）；`HyLoupe: An Empirical Study of LLM Agent Trajectory Hierarchical Attribution`（ICSE 2026，CCF-A 但属软工口）；`Which Reasoning Step Is Wrong?`（步级定位+自动修复）；`Answer First, Ask Later`（λ-IF，ICLR 2025，自相矛盾指令的"先答后澄清"协议）
- **Part 2**：`Dissecting Feedback Timing in Recursive Language Models`（ICLR 2026，外部反馈注入轮次的影响）；`Robust Self-Improving Instruction Tuning via Instruction-Response Consistency`（AAAI 2026）；`Self-corote: 多模态指令跟随的自检式学习`（ACL 2026）；`Learning to Explain the Gap: Gap-Aware Alignment for Tool-Use Planning`（工具入参与用户意图间的 gap）；`VPO: 用语言化似然做校准与策略优化`（ICML 2025）
- **Part 3**：`Self-Organizing Agent Teams`（ICML 2025，去中心自组织）；`DynaMate`（ICML 2025，动态拓扑+任务无关拓扑先验）；`Beyond Individual Intelligence: Reliability-Oriented Orchestration`（ICML 2025）；`AgentNet: CRL 协作图进化`（ICML 2025）；`AgentInstruct`（ICML 2025，任务分布由 agent 自生成）；`MaAS: Agentic System Search as Bi-Level MCTS`（NeurIPS 2025）；`Group-in-Group Policy Optimization`（NeurIPS 2025）；`Multi-Agent Design as Mixed-Integer Optimization`（NeurIPS 2025）；`Understanding Agent Collaboration: Voting / Role Effects`（AAAI 2026，角色弱于投票机制的实证）

需要我把这些补上的话说一声，我按同样的双路核验流程走一遍再入库。

---

## 8. 统计

| 文件夹 | 篇数 | 2024 | 2025 | 2026 | 其中 ★（未核到 A 类） |
|---|---|---|---|---|---|
| 1-output-mismatch-attribution | 22 | 4 | 5 | 13 | 2（09、16） |
| 2-stage-optimization | 20 | 2 | 2 | 16 | 0 |
| 3-subagent-design | 21 | 3 | 5 | 13 | 1（16） |
| 合计 | **63 个 PDF** | 9 | 12 | 42 | 3 |

- 占用约 214 MB，全部经 `%PDF` 头校验，无空文件、无损坏。
- **2026（42 篇）**：ICLR 9、AAAI 6（含 SPARE、W2S-AlignTree 两篇 Oral）、ACL 5、ICML 5、**NeurIPS 13、KDD 1、TACL 2**，另有 1 篇（3/16）的 AAAI 2026 记录未确认、按 ARXIV 计。
- **2024–2025（21 篇）**：ICLR 9、ICML 4、NeurIPS 3、ACL 3，另有 2 篇标 ★（1/09、1/16）。

## 9. 建议的下一步

1. 按 §5 四轮连读（序号即顺序），边读边在每篇 PDF 首页标注它对应你系统的哪个环节。
2. 把 1/04、1/05、1/19 的归因协议套到你自己的 trace 上，先量出你的"错配集中在哪一环"，再决定投入 Part 2 的哪一层（这一步决定要不要训模型）。
3. Part 3 的 15/16/19/20 提示：**先做预算对齐的单 agent 基线，再谈拆 subagent**；并行前先量化重探索与对齐成本。
4. 2026 新增的优先阅读：`1/19 AgentForesight`（在线预警）、`2/15 Progress-Advantage`（免费步级信号）、`3/17 ExComm`（探索期通信审计）、`3/19 SquidAgent`（并行成本判据）。
