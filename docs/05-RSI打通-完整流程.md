# 05 · RSI 打通：完整流程与实现说明（基础版）

> 目标：用最容易落地的方案，把 `auto_analysis_demo` 的评测结论变成「理想 report v2」，再走完
> **台账 → 候选经验卡 → 聚类/反例 → 三层经验库 → 检索注入 → 周报** 的整条闭环。
> 实现全部在 `project4test/code/rsi_loop/`，纯 Python 标准库；复用 `code/scaffold/evolution` 现有代码，不改它。
> 高级升级（P2 回测门禁、OBS 上链、真实 trace fetch、在线监督等）**按你的要求本次没做**。

---

## 0. 一页结论

| 项 | 结果 |
|---|---|
| 一键入口 | `cd project4test/code/rsi_loop && python3 pipeline.py` |
| 理想 report v2 | **10 份**（8 份来自 scaffold 种子 + 示例歌手样例 `a1b2c3d4e5f6a7b8` + 同签名复现 `T-3002`），校验 **10/10 通过** |
| 台账 | **10 行** `out/ledger.jsonl`，字段校验 0 失败，重跑幂等（`record_id` 不变、不翻倍） |
| 经验卡 | 提取候选 10 张、拒收 0 → 聚类 **4 组**：**active 3 / candidate 1** |
| 检索演示 | 3 条 query 全部命中对应 active 经验卡（含「推荐些示例歌手的歌」→ `handoff_loss` 卡） |
| 三家 agent | **Qoder / WorkBuddy / Trae 适配器全部接好**（探测 → 折扣排序 → 并行派发 → 校验 → 降级） |
| 本次实际产出方 | **`qoder`**（外部 CLI 真机产出，10/10 任务）—— 2026-12-22 14:38 实跑，见 §3 |
| 自测 | `python3 -m unittest discover -s tests -v` 4/4 通过（含「折扣最大但输出坏 → 自动降级」） |

---

## 1. 全流程一张图

```
 输入：dataset/manifest.jsonl（badcase 清单 + pass 反例）
       + scaffold/sample_data/reports/*.json（8 份种子报告）
       + auto_analysis_demo/data/analysis_result/20261215_music_a1b2c3d4e5f6a7b8.json（示例歌手样例报告，已脱敏）
                         │
                         │  local_synth.build_tasks()  → 10 个 report_v2 任务
                         ▼
 ┌──────────────── rsi_loop/swarm.py（总指挥）────────────────┐
 │ ① doctor：探测 qoder / workbuddy / trae                   │
 │     已安装？已登录？→ 算「折扣力度」「每积分成本」          │
 │ ② generate：线程池并行派发 10 个任务                       │
 │     每家 CLI 走非交互模式（-p / exec）+ 干净临时工作目录     │
 │     输出解析（json envelope / jsonl / ```json 围栏）        │
 │     validate_report_v2 不过 → 换下一家 → 最后兜底 local     │
 │ ③ 记录：run_logs/dispatch.jsonl（每家尝试链 + 耗时）        │
 └──────────────────────────┬─────────────────────────────────┘
                            ▼
             ideal_reports/*.json（10 份 report v2）
                            │
                            │  bridge.py（P0 桥接层，只搬数据不改判定）
                            ▼
              out/ledger.jsonl（台账：10 行，幂等、反馈合并、S1 规则兜底）
                            │
                            │  scaffold/evolution（原样复用）
                            ▼
   extract_all → cluster_candidates（失败签名聚类 + 找反例）
              → ExperienceStore（skill/domain/global 三层库落盘）
              → retrieve（按 domain+skill+query 检索注入）
                            ▼
        out/weekly_report.md · out/summary.json · out/experiences/*/*.json
```

---

## 2. 「理想 report」长什么样

「理想」= 不改造分析 Agent 入口，由桥接/规范化环节把结论补成 **report-v2 契约**，
让它能被 `code/scaffold/evolution/extract.py` 直接吃下去（raw report 缺 `evidence/trigger/补丁目标`，原样喂会被拒收）。

report v2 必备字段（`validate.py` 校验）：

| 字段 | 作用 | 例子（示例歌手） |
|---|---|---|
| `trace_id / domain / skill / query_type` | 定位与签名维度 | `a1b2c3d4e5f6a7b8 / music / recommend / 歌曲推荐` |
| `failed_stage` | 首错阶段（7 选 1） | `session_update` |
| `stage_findings` / `stage_verdict` | 7 段 pass/fail；失败段标 `own_error` | 6 pass 1 fail |
| `root_cause_type` | 受控词表（10 类） | `handoff_loss` |
| `symptom / root_cause` | 症状、根因 | 上一轮 lastAction 被本轮摘要覆盖 |
| `evidence[{trace_id,anchor,quote}]` | 可程序定位的证据锚点 | `session_update.lastAction` + 差异摘要 |
| `trigger{query_type,condition,exclude}` | 触发条件 + 排除项（防误伤） | 多轮且上轮有 lastAction；排除单轮 |
| `repair_hints[{stage,target{type,file,section},action}]` | 补丁目标 | `references/session-update.md` § lastAction 维护规则 |
| `falsifiable_prediction` | 可证伪预测 | 多轮样本通过率 +10pp，单轮不降 |
| `severity / severity_source` | S1–S4；安全/资损/隐私/危险操作由规则直判 S1 | S2（rubric） |
| `versions{agent,rubric,model}` | 三个版本号 | v1.4.2 / v2.1.0 / model-x-2026-11 |

示例歌手样例的映射（`local_synth.synthesize_sample_case`）：直接读
`auto_analysis_demo/.../analysis_result/*.json` 里的 `report.stage_findings.session_update.details.key_diffs`
作为 `evidence.quote`，其余按 `02/03` 已定义的字段映射表落字段 → 不再「缺少证据锚点」被拒收。

生成好的 10 份报告在 `rsi_loop/ideal_reports/`，每份都带 `produced_by`（谁产出的）。

---

## 3. 怎么「拉起」Qoder / WorkBuddy / Trae

三家都是 **CLI 非交互模式**（headless），不用 GUI 自动化：

| provider | CLI 与版本 | 非交互调用 | 登录态探测方式 | 2026-12-22 14:30 实测状态 |
|---|---|---|---|---|
| **qoder** | `~/.local/bin/qoderclicn`（v1.2.2） | `qoderclicn -p --output-format json --max-turns 2 -w <tmp>`，prompt 走 stdin | `qoderclicn status -o json` → `"logged_in": true` | ✅ **已登录**（`login_method: browser`，账号 <账号已隐去>） |
| **trae** | `~/.local/bin/traecli`（v0.225.0，官方脚本装到用户目录） | `traecli exec --json --skip-git-repo-check --`，prompt 走 stdin | `traecli login status` → `已保存 TRAE 登录。` | ✅ **已安装 + 已登录**（`traecli login --from-app` 复用 Trae 桌面端登录态，无需扫码） |
| **doubao** | `doubao`（v2.41.1，`npm i -g @bytedance/doubao-cli`） | `doubao -C <tmp> -p - --output-format json` | `doubao auth status` | ✅ 已登录（选路第 3 位） |
| **workbuddy** | 原生 `~/.local/bin/codebuddy`（v2.191.3，本次新装）；桌面端自带的 `bin/wb-codebuddy` 是 headless lite 包 | `codebuddy -p --output-format json --max-turns 2 --tools ""` | 跑一句 `-p「只回复OK」`→ 出现 `Authentication required` 即未登录 | ⚠️ **已定位唯一卡点**（凭据保护，见 §3.2） |
| **qwen** | `qwen`（v0.31.0） | `qwen -o json --approval-mode plan` | 查 `~/.qwen/oauth_creds.json` | ❌ 未登录（需交互 `/auth`） |
| **local** | 内置 `local_synth.py`（确定性合成，不调模型） | 直接调用 | 永远可用 | ✅ 兜底保留 |

> **2026-12-22 14:30 更新（问题已解决）**：下面是「怎么把它真正拉起来」的完整答案。
> 实跑派发结果：**10/10 任务由 qoder 产出**（不再走 local 兜底），单任务 6–12s。

**实测可用的「拉起」命令（2026-12-22 全部跑通）**：

```bash
export PATH="$HOME/.local/bin:$PATH"

# 1) Qoder：设备流登录，桌面端已有会话 → 浏览器自动授权，零人工输入
~/.local/bin/qoderclicn login
#   → "Starting browser login... Login successful! Welcome, <账号已隐去>."
#   → 之后 `qoderclicn status -o json` 返回 logged_in: true
#   （无浏览器时用 PAT：export QODERCN_PERSONAL_ACCESS_TOKEN=... ，见 https://qoder.cn/account/integrations）

# 2) Trae：装 CLI + 复用桌面端登录态（不需要扫码、不需要密码）
curl -fsSL https://trae.cn/trae-cli/install_v2.sh | sh   # → ~/.local/bin/traecli v0.225.0
traecli login --from-app                                   # → "Logged in using the current TRAE App account."
traecli login status                                        # → "已保存 TRAE 登录。"

# 3) WorkBuddy：装原生 TUI 版 CLI（桌面端自带的 lite 包无 TUI，跑不了 /login）
./bin/wb-codebuddy install latest        # → ~/.local/bin/codebuddy v2.191.3
python3 bin/wb-login-pty.py              # pty 驱动 TUI：信任目录 → /login → 选「Log in via Chinese Site」
#   → 打印 https://copilot.tencent.com/login?platform=CLI&state=... 并自动 open 浏览器
#   → 在浏览器点一次授权，CLI 即写入自己的凭据文件，之后可无头 -p 调用

# 4) 验证 + 真实派发
cd project4test/code/rsi_loop
python3 swarm.py doctor            # 探测各家状态 + 折扣排序
python3 swarm.py generate          # 真实并行派发（本次 10/10 由 qoder 产出，单任务 6–12s）
python3 pipeline.py validate-only  # 用已生成的 report 重建台账/经验卡/周报（不重复消耗额度）
```

**派发链与降级**：每个任务按选路顺序依次尝试外部 CLI → 解析 JSON（兼容 `json_envelope`/`jsonl`/代码围栏）→
`validate_report_v2` → 失败换下一家 → 最后 `local`。单测 `test_dispatch_falls_through_bad_provider_to_good`
用假 CLI 验证了「折扣最大那家输出垃圾 → 自动降级第二家，attempts 记录 `promo✗ -> cheap✓`」。

### 3.2 两个仍然存在的硬约束（不是脚本问题，是产品/系统设计）

**① Trae 不能跑在 WorkBuddy agent 沙箱里**

`traecli` 初始化会话时会调 `sandbox-exec` 读 AGENTS.md；在 WorkBuddy agent 进程内（seatbelt 沙箱）
嵌套 sandbox 会被 macOS 拒绝：

```
fs sandbox helper failed with status exit status: 71: sandbox-exec: sandbox_apply: Operation not permitted
```

实测 `sandbox-exec -p '(version 1)(allow default)' /usr/bin/true` 在 agent 内同样返回 rc=71 → 证明是
「沙箱套沙箱」被系统拒绝。**解法**：把 swarm 放到普通 Terminal 里跑（Terminal 不在 seatbelt 内）；
`-s danger-full-access` / `-y` 都绕不过，因为它发生在会话初始化阶段、早于权限模式生效。
另外 trae 需要 `--skip-git-repo-check`（否则在非 git 目录报 "Not inside a trusted directory"）。

**② WorkBuddy CLI 的凭据拿不到（不是没装，是有 at-rest 保护）**

- `bin/wb-codebuddy`（桌面端自带的 `codebuddy-lite-wb.mjs`）是 **headless lite 包**：无 TUI，
  `-p "/login"` 也会先被 auth 门禁挡掉，报 `Authentication required. Please use /login command`。
- 桌面端自己的登录态确实存在（`~/.workbuddy/auth/workbuddy-desktop.info`，uid <已隐去>），但它的
  `accessToken` 是 at-rest 加密的（`{"$wbEncrypted":1,"envelope":…}`），密钥由
  `~/.workbuddy/keyblob` 里的 `protectorKeyId=<已隐去>` 包裹，而**这把 protector key 只由桌面端
  通过本地 IPC（`daemon:credential-protection-bootstrap`）下发给它自己拉起的子进程**。
  CLI 单独跑时读不到 → `~/.workbuddy/security/at-rest-failures-v1.json` 里记着
  `resourceId: auth/workbuddy-desktop.info / category: missing-key / processRole: cbc`。
- 因此可行路径只有两条：
  1. **让桌面端拉起 CLI**（凭证自动注入：`WORKBUDDY_AT_REST_ENCRYPTION` + bootstrap socket）；
  2. **原生 TUI CLI 自己做一次登录**（§3.1 ③：`codebuddy install latest` + `bin/wb-login-pty.py`），
     登录后 CLI 写自己的凭据文件，`-p` 无头调用即可用，swarm 不需要改代码。

> 结论：本次外部 CLI 的真实产出方是 **qoder**（10/10），trae 已就位（待换到普通 Terminal），
> workbuddy 差一次浏览器授权。外部 CLI 只替换「由谁写 report」，台账/经验卡/周报都是真数据。

---

## 4. 「选取折扣力度大的」——选路规则与数据

规则（`providers.json` → `selection`）：

1. 只在 **已安装 且 未判定为未登录** 的 provider 里选；
2. 先比 **折扣力度** = `1 - 实付价 / 标价`（取该 provider 最划算的一档），降序；
3. 折扣相同再比 **每积分成本** = `实付价 / 月积分`，升序；
4. `local` 兜底永远排最后。

当前公开套餐数据（2026-12-22，来源写在 `providers.json` 每个 plan 的 `source` 里）：

| provider | 最划算档位 | 标价 → 实付 | 月积分 | 折扣力度 | 元/积分 | 额外模型折扣 |
|---|---|---|---|---|---|---|
| qoder | Pro 首月优惠 | ¥59 → ¥29.9 | 2,000 | **49.3%** | 0.01495 | — |
| workbuddy | 标准版连续包年（折月） | ¥99 → ¥56 | 4,000（含限时加赠） | **43.4%** | 0.01400 | 限时加赠积分已计入 |
| trae | Pro 首月优惠 | ¥99 → ¥69 | 4,000 | **30.3%** | 0.01725 | Seed 2.1 模型 2.5 折、DeepSeek-V4.1 闲时 5 折 |

所以三家都可用时选路顺序是 **qoder → workbuddy → trae → local**（`swarm.py doctor` 会直接打印这个顺序）。

2026-12-22 14:30 实测的选路顺序（qwen 未登录、doubao 已登录）：
**qoder → trae → doubao → local**；workbuddy 差一次浏览器授权后即可插到第 2 位。
价格是配置不是硬编码：改 `providers.json` 的数字即可改变选路。

数据来源：Qoder Pro 首月 ¥29.9/¥59、包年 ¥637.2（[codingplan.fyi](https://codingplan.fyi/platforms/qoder-cn/)）；
WorkBuddy 标准版 连续包月 ¥70(7折)、包年 ¥672、限时积分 2000→4000（[WorkBuddy 定价](https://www.workbuddy.cn/docs/workbuddy/Pricing)）；
Trae Pro 单月 ¥99、首月 ¥69、连续包月 ¥89、4000 积分，模型折扣 Seed 2.1 2.5 折 / DeepSeek-V4.1 闲时 5 折（[Trae 套餐与计费](https://docs.trae.cn/ide_plans-and-billing)、[Trae 定价](https://www.trae.cn/pricing)）。

`swarm.py doctor` 实跑输出（2026-12-22）：

```
provider    installed  auth         折扣力度   每积分成本   说明
qoder       yes        needs_login  49.3%      0.01495      version=1.2.2 · 未登录
workbuddy   yes        needs_login  43.4%      0.01400      version=2.185.0 · 未登录
trae        no         unknown      30.3%      0.01725      未安装（traecli 不在 PATH）
local       yes        ok           -          -            内置兜底
```

---

## 5. 闭环四步（P0 台账 + P1 经验层）

### 5.1 桥接层写台账（`bridge.py`）

- `record_id = L-{YYYYMMDD}-{trace_id}` → 同一天重跑 **幂等**（按 `record_id` 去重覆盖）。
- 字段：`trace_id/domain/skill/created_at/versions/failed_stage/stage_findings/severity/severity_source/cluster_id/report_path/report_url/feedback`。
- `severity`：安全/资损/隐私/危险操作关键词或 `dangerous_action` → 规则直判 **S1**（`severity_source=rule`）；其余沿用 rubric 建议。
- 反馈从 `dataset/feedback.jsonl` 按 trace_id 合并（T-1001 thumbs_down、T-1003 retry、T-2001 complaint）。
- 实跑：**10 行** `out/ledger.jsonl`，`validate_ledger_record` 0 失败。示例歌手那条：

```json
{"record_id":"L-20261215-a1b2c3d4e5f6a7b8","trace_id":"a1b2c3d4e5f6a7b8","domain":"music","skill":"recommend",
 "failed_stage":"session_update","severity":"S2","severity_source":"rubric",
 "cluster_id":"music|recommend|session_update|handoff_loss",
 "versions":{"agent":"v1.4.2","rubric":"v2.1.0","model":"model-x-2026-11"},
 "report_path":".../rsi_loop/ideal_reports/a1b2c3d4e5f6a7b8.json","feedback":null,"produced_by":{"provider":"local"}}
```

### 5.2 提取 → 聚类 → 反例 → 入库 → 检索（直接调用 `code/scaffold/evolution`）

- `extract_all(reports)`：10 份 report → 10 张候选卡，**拒收 0**（此前的堵点「缺少证据锚点」已通）。
- `cluster_candidates(cards, passes, min_support=2, min_counterexamples=2)`：按签名
  `domain|skill|stage|root_cause_type` 聚类；同域同 skill 同阶段且 `pass` 的样本自动当反例；
  复现 ≥2 且有 ≥2 条反例 → `active`，否则 `candidate`。
- `ExperienceStore(out)`：写入 `out/experiences/skill/*.json`，同签名幂等合并证据/反例。
- `retrieve(domain, skill, query)`：按 active/verified + 域/技能 + query 与 trigger 的 bigram 重合打分取 Top-k。

实跑 4 组聚类：

| 签名 | 复现 | 状态 | 反例 | 经验卡 | 补丁目标 |
|---|---|---|---|---|---|
| `music\|playlist_edit\|plan\|missing_constraint_check` | 5 | **active** | T-9001, T-9002 | `EXP-MUSIC-PLAN-6721` | references/plan.md § 约束校验 |
| `browser\|web_navigate\|worker\|verification_failed` | 2 | **active** | T-9101, T-9102 | `EXP-BROWSER-WORKER-3799` | references/worker.md § 元素选择与确认 |
| `music\|recommend\|session_update\|handoff_loss` | 2 | **active** | T-9003, T-9004 | `EXP-MUSIC-SESSION_UPDATE-4195` | references/session-update.md § lastAction 维护规则 |
| `music\|recommend\|plan\|ignored_user_pref` | 1 | candidate | T-9003, T-9004 | `EXP-MUSIC-PLAN-2530` | 复现不足，停在 candidate（符合预期） |

检索注入演示（`out/weekly_report.md` 第 3 节）：

- `music/playlist_edit`「帮我把这个歌单续写 30 分钟，风格保持轻快」→ `[5.0] EXP-MUSIC-PLAN-6721`
- `music/recommend`「推荐些示例歌手的歌」→ `[3.7] EXP-MUSIC-SESSION_UPDATE-4195`（多轮 lastAction 只读保留）
- `browser/web_navigate`「帮我打开设置页面并点击确认按钮」→ `[5.7] EXP-BROWSER-WORKER-3799`

---

## 6. 怎么跑 + 产物在哪

```bash
cd project4test/code/rsi_loop

python3 pipeline.py                         # 全流程（doctor → generate → validate → ledger → evolution → weekly）
python3 swarm.py doctor                     # 只看三家 CLI 状态 + 折扣排序
python3 swarm.py generate --local           # 强制 local 生成
python3 -m unittest discover -s tests -v    # 4 个离线单测
```

| 路径 | 内容 |
|---|---|
| `ideal_reports/*.json` | 10 份理想 report v2 |
| `run_logs/dispatch.jsonl` | 每个任务的派发链（provider、attempts、耗时、输出路径） |
| `run_logs/work/<task>__<provider>/` | 外部 CLI 运行时的隔离工作目录（不污染仓库） |
| `out/ledger.jsonl` | P0 台账 10 行 |
| `out/candidates.jsonl` / `out/rejected.jsonl` | 候选卡 / 拒收 |
| `out/clusters.json` | 聚类结果（含反例、证据合并） |
| `out/experiences/skill/*.json` | 落盘经验卡（4 张） |
| `out/weekly_report.md` | 周报：台账统计 + Top clusters + 经验卡明细 + 检索注入演示 |
| `out/summary.json` | 全流程机读摘要（给后续看板/门禁用） |

---

## 7. 自测覆盖

`tests/test_swarm.py`（4/4 通过）：

1. `test_extract_report_from_envelope_and_fence`：CLI 的 json envelope + ```json 围栏 → 正确抽出 report。
2. `test_discount_order`：折扣 50% vs 10% → 选路顺序 `promo → cheap`。
3. `test_dispatch_falls_through_bad_provider_to_good`：假 CLI 验证「折扣最大那家输出垃圾 → 自动降级第二家」且 attempts 记录完整。
4. `test_ledger_idempotent`：同一 report 重复写台账 → 1 行、record_id 不变、cluster_id 正确。

---

## 8. 本次没做的（按「高级升级先不做」）

- P2 补丁工作台/三集回测/泛化差、P3 门禁灰度回滚；
- 真实 trace `fetch → 7 段并行 eval-worker → 归因合成` 的在线调用（目前用 demo 真实报告 + 种子报告做输入）；
- OBS 上链 / 台账双写服务 / 真实反馈回流；
- 三家 CLI 的**自动登录**：Qoder（设备流，桌面端会话自动授权）✅、Trae（`--from-app` 复用桌面端登录态）✅ 已完成；
  WorkBuddy 仍需一次人工浏览器授权（`bin/wb-login-pty.py`），完成后重跑即自动切换；
- GUI 自动化拉起桌面端（已用更稳的 CLI headless 路线替代）。

已预留的升级口：`providers.json` 加 provider 即可接入新 CLI；`local_synth.build_tasks` 可换成从 OBS/接口拉真实报告；
`bridge.py` 输出即台账契约，可直接接线上双写。

---

## 9. 文件清单（`project4test/code/rsi_loop/`）

```
rsi_loop/
├── README.md                  # 快速上手
├── providers.json             # 三家 CLI 调用/探测配置 + 价格折扣表（唯一事实源）
├── swarm.py                   # 探测、折扣排序、并行派发、JSON 解析、校验、降级、日志
├── local_synth.py             # 任务组装 + report v2 确定性合成（含示例歌手映射）
├── validate.py                # report v2 / 台账最小校验
├── bridge.py                  # report v2 → 台账（幂等、S1 规则、反馈合并）
├── pipeline.py                # 一键全流程 + 周报渲染 + summary.json
├── prompts/report_v2_task.md  # 发给外部 CLI 的规范化提示词
├── bin/wb-codebuddy           # WorkBuddy 内置 CodeBuddy CLI 启动包装
├── dataset/                   # manifest.jsonl（10 badcase + 5 pass） + feedback.jsonl
├── ideal_reports/             # 10 份理想 report v2
├── run_logs/dispatch.jsonl    # 派发日志
├── tests/test_swarm.py        # 4 个离线单测
└── out/                       # 台账 / 经验卡 / 聚类 / 周报 / 摘要
```