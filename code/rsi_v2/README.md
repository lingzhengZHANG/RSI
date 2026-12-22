# rsi_v2 · RSI 全流程（评审优化版）

对 `../rsi_loop/`（基础版）评审后的重构，修复其结构性问题与 7 处具体缺陷。
纯 Python 标准库 3.9+；提取/聚类/存储复用 `../scaffold/evolution`，不重写。

## 一键跑通

```bash
cd project4test/code/rsi_v2
python3 pipeline.py                        # 全流程：ingest → validate → ledger → evolve → lifecycle → gate → inject → report
python3 pipeline.py --strict               # CI/定时任务用：任一步失败退出码 1
python3 pipeline.py --reports-dir <dir>    # 换分析产物投放目录（接真实数据就改这里）
python3 tests/test_v2.py -v                # 11 个回归测试（每条对应基础版的一个真实缺陷）
```

## 模块

| 文件 | 职责 | 对应基础版的问题 |
|---|---|---|
| `contract.py` | report v2 强校验：字段 + 一致性（failed_stage↔stage_findings↔evidence 互相印证） | v1 只查字段存在性 |
| `severity.py` | S1 规则直判，带否定保护（「无支付/不存在扣费」不误判） | v1 裸子串匹配 |
| `ledger.py` | 幂等台账：**追加式**合并 + 反馈合并 + 签名跨天复发追踪 | v1 全量覆盖写、无复发统计 |
| `evolve.py` | 提取→聚类→反例→三层库（复用 scaffold）+ 生命周期治理（TTL/零命中降权） | v1 无治理 |
| `gate.py` | 门禁：预测解析成结构化指标 + 反例回归检查 + 冲突检测 → INJECT / NEEDS_HUMAN / BLOCKED；`verify_after_patch` 是 P2 回测的预留接口 | v1 完全没有 |
| `inject.py` | 产出可直接拼进业务 prompt 的注入块（global 铁律 + skill Top-k） | v1 只 print |
| `report.py` | 周报：复发趋势 / 门禁队列 / 待人工事项 / 库健康度 | v1 缺趋势与健康度 |
| `pipeline.py` | 8 步编排，每步独立 try/except（单条脏数据不炸全批） | v1 单任务失败炸全批 |

## 数据约定（重要）

- `data/reports/*.json` 是**投放区**：真实分析 Agent 的 report.json 落进来即被全流程消化，
  下游零改动。当前目录里的 10 份是演示数据（源自基础版的种子 + 示例歌手脱敏样例）。
- `data/eval/` 是**扩展评测数据集**（`gen_eval_dataset.py` 生成）：补齐 7 个 failed_stage、
  10 类 root_cause_type、新 domain（office/code/shopping）、S1 危险操作、否定句边界、
  跨天复发、矛盾报告与缺字段报告（后两者用于验证拒收路径）。跑法：
  `python3 pipeline.py --reports-dir data/eval/reports --manifest data/eval/manifest.jsonl --feedback data/eval/feedback.jsonl --out out_eval`
- 每行台账带 `source` 字段（`analysis_agent | synthetic_demo`），周报公示合成数据行数——
  基础版「用含答案的清单合成报告再自证闭环」的循环论证问题，在这里被显式暴露而不是隐藏。
- 外部 CLI（qoder/workbuddy/trae）派发属「换一种 report 生产方式」，是正交组件，不进核心流水线。

## 产物

`out/ledger.jsonl`（台账）· `out/experiences/{skill,domain,global}/*.json`（三层经验库）·
`out/weekly_report.md`（周报）· `out/summary.json`（机读摘要，供看板/门禁）

评审与问题清单全文见 `../../docs/06-RSI评审与优化.md`；第二轮扩展评测发现并修复的缺陷见
`../../docs/07-扩展评测与缺陷修复.md`。
