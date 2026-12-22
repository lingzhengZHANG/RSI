# rsi_loop · RSI 打通（基础版）

把「理想 report v2 → 台账 → 经验卡 → 检索 → 周报」串成一条可重复执行的闭环。
纯 Python 标准库，Python 3.9+ 直接跑；复用 `../scaffold/evolution` 的提取/聚类/存储/检索代码。

## 一键跑通

```bash
cd project4test/code/rsi_loop
python3 pipeline.py            # 全流程：探测 → 生成 10 份理想 report → 台账 → 经验卡 → 周报
python3 swarm.py doctor        # 只看三家 CLI 的安装/登录状态与折扣排序
python3 -m unittest discover -s tests -v   # 4 个离线自测（折扣排序、降级链、输出解析、台账幂等）
```

产物：`ideal_reports/*.json`、`run_logs/dispatch.jsonl`、`out/ledger.jsonl`、
`out/experiences/`、`out/clusters.json`、`out/weekly_report.md`、`out/summary.json`。

## 五家 agent 怎么「拉起」

| provider | CLI | 非交互命令 | 登录 |
|---|---|---|---|
| qoder | `~/.local/bin/qoderclicn`（v1.2.2，已装） | `qoderclicn -p --output-format json --max-turns 2 -w <workdir>`（prompt 走 stdin） | `qoderclicn login` 或 `QODERCN_PERSONAL_ACCESS_TOKEN` |
| workbuddy | `bin/wb-codebuddy`（包装 WorkBuddy 自带的 CodeBuddy CLI 2.185.0） | `bin/wb-codebuddy -p --output-format json --max-turns 2 --tools ""` | `bin/wb-codebuddy` 首次运行按提示 `/login` |
| trae | `traecli` | `traecli exec --json --`（prompt 走 stdin） | `traecli login` |
| qwen | `qwen`（Qwen Code CLI，`npm i -g @qwen-code/qwen-code`） | `qwen -o json --approval-mode plan`（prompt 走 stdin） | `qwen` 进入交互界面后 `/auth`（OAuth 每天 1000 次免费） |
| doubao | `doubao`（豆包 CLI，`npm i -g @bytedance/doubao-cli`） | `doubao -C <workdir> -p - --output-format json`（prompt 走 stdin） | `doubao login` 扫码 |
| local | 内置 `local_synth.py` | 不调用外部模型 | 永远可用（兜底） |

选路：只在「已安装且未判定为未登录」的 provider 中选，先按折扣力度
`1 - 实付/标价` 降序、再按 `实付/积分` 升序（配置在 `providers.json`）。
失败自动降级到下一家，最后兜底 `local`；每次派发链写进 `run_logs/dispatch.jsonl`。

## 文件

| 文件 | 作用 |
|---|---|
| `providers.json` | 三家 CLI 的探测/调用命令 + 套餐价格折扣表（唯一事实源） |
| `swarm.py` | doctor 探测、折扣排序、线程池并行派发、JSON 提取、校验、降级、日志 |
| `prompts/report_v2_task.md` | 发给外部 CLI 的 report-v2 规范化提示词 |
| `local_synth.py` | 任务组装 + 确定性 report v2 合成（示例歌手样例映射、种子报告补全） |
| `validate.py` | report v2 / 台账记录的最小校验 |
| `bridge.py` | report v2 → 台账一行（P0，record_id 幂等，反馈合并，S1 规则兜底） |
| `pipeline.py` | 一键全流程 + 富周报渲染 + summary.json |
| `bin/wb-codebuddy` | WorkBuddy 内置 CodeBuddy CLI 的启动包装 |
| `tests/test_swarm.py` | 离线单测（含假 CLI 验证「折扣最大但输出坏 → 自动降到下一家」） |
| `dataset/` | manifest（10 个 badcase + 6 个 pass 反例）+ feedback |
| `ideal_reports/` | 10 份理想 report v2 产物 |
| `out/` | 台账、经验卡、聚类、周报、摘要 |

完整流程说明见 `../../docs/05-RSI打通-完整流程.md`。