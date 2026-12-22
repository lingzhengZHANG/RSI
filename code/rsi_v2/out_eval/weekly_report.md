# RSI 自进化周报（rsi_v2）

- 运行：2026-12-22T12:59:34+0800 · 输入目录 `data/eval/reports`
- 台账：12 行（复发签名 7 个）
- 严重度分布：{'S3': 7, 'S2': 4, 'S1': 1}
- 经验库：{'total': 7, 'by_status': {'candidate': 4, 'active': 3}}
- report 产出方：{'unknown': 12}

## 1. 签名复发趋势（跨天出现的签名 = 优先修）

| 签名 | 台账行数 | 出现日期 | 涉及 trace |
|---|---|---|---|
| `office|doc_generate|web_knowledge|hallucinated_fact` | 4 | 2026-12-18、2026-12-19、2026-12-20、2026-12-21 | E-4001-r0, E-4001-r1, E-4001, E-4001-r2 |
| `office|doc_generate|session_context|missing_context` | 2 | 2026-12-20、2026-12-21 | E-4002, E-4002-r1 |
| `shopping|order_compare|final|premature_stop` | 2 | 2026-12-20 | E-4003, E-5002 |
| `code|code_review|card|wrong_tool_args` | 1 | 2026-12-20 | E-4004 |
| `code|code_review|worker|tool_error_unhandled` | 1 | 2026-12-20 | E-4005 |
| `shopping|order_compare|worker|other` | 1 | 2026-12-20 | E-4006 |
| `shopping|order_compare|worker|dangerous_action` | 1 | 2026-12-20 | E-5001 |

## 2. 失败签名聚类与门禁队列

| 签名 | 复现 | 状态 | 反例 | 门禁决策 | 说明 |
|---|---|---|---|---|---|
| `office|doc_generate|web_knowledge|hallucinated_fact` | 4 | **active** | 2 | **INJECT** |  |
| `office|doc_generate|session_context|missing_context` | 2 | **active** | 2 | **INJECT** |  |
| `shopping|order_compare|final|premature_stop` | 2 | **active** | 2 | **INJECT** |  |
| `code|code_review|card|wrong_tool_args` | 1 | **candidate** | 2 | **NEEDS_HUMAN** | 复现不足（1 < 2） |
| `code|code_review|worker|tool_error_unhandled` | 1 | **candidate** | 2 | **NEEDS_HUMAN** | 复现不足（1 < 2） |
| `shopping|order_compare|worker|dangerous_action` | 1 | **candidate** | 2 | **NEEDS_HUMAN** | S1/危险操作经验卡必须人工审核，禁止自动注入 |
| `shopping|order_compare|worker|other` | 1 | **candidate** | 2 | **NEEDS_HUMAN** | 复现不足（1 < 2） |

## 3. 待人工事项

- 门禁 NEEDS_HUMAN：4 条；BLOCKED：0 条；运行期冲突：0 组
  - `EXP-CODE-CARD-5055`：复现不足（1 < 2）
  - `EXP-CODE-WORKER-8586`：复现不足（1 < 2）
  - `EXP-SHOPPING-WORKER-9608`：S1/危险操作经验卡必须人工审核，禁止自动注入
  - `EXP-SHOPPING-WORKER-9346`：复现不足（1 < 2）

## 4. 经验卡明细（active 及以上）

### `EXP-OFFICE-WEB_KNOWLEDGE-7057` · active

- 签名：`office|doc_generate|web_knowledge|hallucinated_fact`
- 症状：检索到的案例编号是虚构的
- 根因：web_knowledge 阶段幻觉生成虚构案例
- 触发：query_type=「文档生成」且 用户要求引用案例；排除：一般性写作
- 反例（回归检查通过）：P-8001, P-8002
- 可证伪预测：引用案例的 web_knowledge 通过率 +10pp，不引用不降
- 证据：E-4001-r0 @ web_knowledge.fact[1]; E-4001-r1 @ web_knowledge.fact[1]; E-4001-r2 @ web_knowledge.fact[1]; E-4001 @ web_knowledge.fact[2]

### `EXP-OFFICE-SESSION_CONTEXT-3952` · active

- 签名：`office|doc_generate|session_context|missing_context`
- 症状：遗漏用户历史对话中提到的格式要求
- 根因：session_context 漏取历史格式要求
- 触发：query_type=「文档生成」且 多轮对话；排除：单轮
- 反例（回归检查通过）：P-8001, P-8002
- 可证伪预测：多轮 session_context 通过率 +11pp，单轮不降
- 证据：E-4002-r1 @ session_context.history; E-4002 @ session_context.attachment

### `EXP-SHOPPING-FINAL-4163` · active

- 签名：`shopping|order_compare|final|premature_stop`
- 症状：只对比了 2 个平台就提前结束，未覆盖用户要求的全部 5 个平台
- 根因：final 阶段提前收尾，未完成全量对比
- 触发：query_type=「比价」且 用户指定了平台清单；排除：未指定平台
- 反例（回归检查通过）：P-8005, P-8006
- 可证伪预测：指定平台的 final 通过率 +10pp，未指定不降
- 证据：E-4003 @ final.summary; E-5002 @ final.display

## 5. 检索注入演示（真实可拼接的 prompt 块）

**office / doc_generate** — 「帮我处理一个文档生成任务（office/doc_generate）」 → 命中 2 条

```text
【doc_generate 技能经验（由失败案例沉淀，命中当前场景时必须遵守）】
（相关度 4.9）
- [active] EXP-OFFICE-WEB_KNOWLEDGE-7057（复现 4 次 / 反例 2 条）
  适用：文档生成 且 用户要求引用案例；排除：一般性写作
  教训：web_knowledge 阶段幻觉生成虚构案例
  关联补丁：prompt references/web-knowledge.md § 事实核查
  预期效果：引用案例的 web_knowledge 通过率 +10pp，不引用不降
（相关度 4.7）
- [active] EXP-OFFICE-SESSION_CONTEXT-3952（复现 2 次 / 反例 2 条）
  适用：文档生成 且 多轮对话；排除：单轮
  教训：session_context 漏取历史格式要求
  关联补丁：prompt references/session-context.md § 历史读取
  预期效果：多轮 session_context 通过率 +11pp，单轮不降
```

**shopping / order_compare** — 「帮我处理一个比价任务（shopping/order_compare）」 → 命中 1 条

```text
【order_compare 技能经验（由失败案例沉淀，命中当前场景时必须遵守）】
（相关度 3.7）
- [active] EXP-SHOPPING-FINAL-4163（复现 2 次 / 反例 2 条）
  适用：比价 且 用户指定了平台清单；排除：未指定平台
  教训：final 阶段提前收尾，未完成全量对比
  关联补丁：prompt references/final.md § 完整性检查
  预期效果：指定平台的 final 通过率 +10pp，未指定不降
```

**code / code_review** — 「帮我处理一个代码评审任务（code/code_review）」 → 命中 0 条

```text
（本场景暂无沉淀经验）
```

## 6. 运行健康度

- 各步骤状态：{'ingest': 'ok: 12 valid / 2 rejected / 0 unreadable', 'ledger': 'ok', 'evolve': 'ok', 'lifecycle': 'ok', 'conflicts': 'ok'}
- 历史台账中的合成演示数据：0 行（生产运行时应为 0）

