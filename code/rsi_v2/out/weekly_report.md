# RSI 自进化周报（rsi_v2）

- 运行：2026-12-22T15:18:20+0800 · 输入目录 `/Users/zhanglingzheng/projects/RSI/project4test/code/rsi_v2/data/reports`
- 台账：10 行（复发签名 4 个）
- 严重度分布：{'S2': 9, 'S3': 1}
- 经验库：{'total': 4, 'by_status': {'active': 3, 'candidate': 1}}
- report 产出方：{'unknown': 10}

## 1. 签名复发趋势（跨天出现的签名 = 优先修）

| 签名 | 台账行数 | 出现日期 | 涉及 trace |
|---|---|---|---|
| `music|playlist_edit|plan|missing_constraint_check` | 5 | 2026-12-15、2026-12-16、2026-12-17 | T-1001, T-1002, T-1003, T-1004, T-1005 |
| `music|recommend|session_update|handoff_loss` | 2 | 2026-12-15、2026-12-16 | d2mdjdnvsg5x6e49, T-3002 |
| `browser|web_navigate|worker|verification_failed` | 2 | 2026-12-15、2026-12-17 | T-2001, T-2002 |
| `music|recommend|plan|ignored_user_pref` | 1 | 2026-12-17 | T-1006 |

## 2. 失败签名聚类与门禁队列

| 签名 | 复现 | 状态 | 反例 | 门禁决策 | 说明 |
|---|---|---|---|---|---|
| `music|playlist_edit|plan|missing_constraint_check` | 5 | **active** | 2 | **INJECT** |  |
| `browser|web_navigate|worker|verification_failed` | 2 | **active** | 2 | **INJECT** |  |
| `music|recommend|session_update|handoff_loss` | 2 | **active** | 2 | **INJECT** |  |
| `music|recommend|plan|ignored_user_pref` | 1 | **candidate** | 2 | **NEEDS_HUMAN** | 复现不足（1 < 2） |

## 3. 待人工事项

- 门禁 NEEDS_HUMAN：1 条；BLOCKED：0 条；运行期冲突：0 组
  - `EXP-MUSIC-PLAN-2530`：复现不足（1 < 2）

## 4. 经验卡明细（active 及以上）

### `EXP-MUSIC-PLAN-6721` · active

- 签名：`music|playlist_edit|plan|missing_constraint_check`
- 症状：计划未回算总时长，生成结果不满足约束
- 根因：plan 阶段缺少硬约束回算校验节点
- 触发：query_type=「歌单续写」且 用户给出总时长或总数量约束；排除：纯推荐、只要风格不要数量
- 反例（回归检查通过）：T-9001, T-9002
- 可证伪预测：带时长约束的 plan 样本通过率 +10pp，不带约束样本不降
- 证据：T-1001 @ plan.step[3]; T-1002 @ plan.step[2]; T-1003 @ plan.step[4]; T-1004 @ plan.step[3]; T-1005 @ plan.step[2]

### `EXP-BROWSER-WORKER-3799` · active

- 签名：`browser|web_navigate|worker|verification_failed`
- 症状：点击了错误按钮，进入了设置页
- 根因：worker 阶段在页面元素语义不明确时未做二次确认
- 触发：query_type=「页面操作」且 页面存在多个相似按钮且当前步骤为点击；排除：页面只有一个明确按钮
- 反例（回归检查通过）：T-9101, T-9102
- 可证伪预测：相似按钮场景的 worker 通过率 +10pp，单按钮场景不降
- 证据：T-2001 @ worker.step[5]; T-2002 @ worker.step[4]

### `EXP-MUSIC-SESSION_UPDATE-4195` · active

- 签名：`music|recommend|session_update|handoff_loss`
- 症状：多轮推荐场景 lastAction 再次被本轮摘要覆盖
- 根因：session_update 未把 lastAction 当作只读字段，第二轮推荐时覆盖了第一轮动作记录
- 触发：query_type=「歌曲推荐」且 多轮会话且上一轮已有 lastAction；排除：单轮会话
- 反例（回归检查通过）：T-9003, T-9004
- 可证伪预测：多轮样本 session_update 通过率 +10pp，单轮样本不降
- 证据：T-3002 @ session_update.lastAction; d2mdjdnvsg5x6e49 @ session_update.lastAction

## 5. 检索注入演示（真实可拼接的 prompt 块）

**music / playlist_edit** — 「帮我处理一个歌单续写任务（music/playlist_edit）」 → 命中 1 条

```text
【playlist_edit 技能经验（由失败案例沉淀，命中当前场景时必须遵守）】
（相关度 5.0）
- [active] EXP-MUSIC-PLAN-6721（复现 5 次 / 反例 2 条）
  适用：歌单续写 且 用户给出总时长或总数量约束；排除：纯推荐、只要风格不要数量
  教训：plan 阶段缺少硬约束回算校验节点
  关联补丁：prompt references/plan.md § 约束校验
  预期效果：带时长约束的 plan 样本通过率 +10pp，不带约束样本不降
```

**browser / web_navigate** — 「帮我处理一个页面操作任务（browser/web_navigate）」 → 命中 1 条

```text
【web_navigate 技能经验（由失败案例沉淀，命中当前场景时必须遵守）】
（相关度 4.7）
- [active] EXP-BROWSER-WORKER-3799（复现 2 次 / 反例 2 条）
  适用：页面操作 且 页面存在多个相似按钮且当前步骤为点击；排除：页面只有一个明确按钮
  教训：worker 阶段在页面元素语义不明确时未做二次确认
  关联补丁：prompt references/worker.md § 元素选择与确认
  预期效果：相似按钮场景的 worker 通过率 +10pp，单按钮场景不降
```

**music / recommend** — 「帮我处理一个歌曲推荐任务（music/recommend）」 → 命中 1 条

```text
【recommend 技能经验（由失败案例沉淀，命中当前场景时必须遵守）】
（相关度 4.7）
- [active] EXP-MUSIC-SESSION_UPDATE-4195（复现 2 次 / 反例 2 条）
  适用：歌曲推荐 且 多轮会话且上一轮已有 lastAction；排除：单轮会话
  教训：session_update 未把 lastAction 当作只读字段，第二轮推荐时覆盖了第一轮动作记录
  关联补丁：prompt references/session-update.md § lastAction 维护规则
  预期效果：多轮样本 session_update 通过率 +10pp，单轮样本不降
```

## 6. 运行健康度

- 各步骤状态：{'ingest': 'ok: 10 valid / 0 rejected / 0 unreadable', 'ledger': 'ok', 'evolve': 'ok', 'lifecycle': 'ok', 'conflicts': 'ok'}
- 历史台账中的合成演示数据：10 行（生产运行时应为 0）

