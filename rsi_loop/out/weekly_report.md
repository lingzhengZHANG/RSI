# RSI 自进化周报（rsi_loop 实跑产物）

- 台账记录：10 条（S1 0 / S2 9 / S3 1）
- 经验卡总数：4；状态分布：{'active': 3, 'candidate': 1}
- 本轮 report 产出方：{'qoder': 10}
- 校验拒收：report 0 份 / 提取拒收 0 条

## 1. 失败签名聚类（Top clusters）

| 签名 | 复现次数 | 状态 | 反例数 | 反例 trace | 补丁目标 |
|---|---|---|---|---|---|
| `music|playlist_edit|plan|missing_constraint_check` | 5 | **active** | 2 | T-9001, T-9002 | references/plan.md § 约束校验 |
| `browser|web_navigate|worker|verification_failed` | 2 | **active** | 2 | T-9101, T-9102 | references/worker.md § 元素选择与确认 |
| `music|recommend|session_update|handoff_loss` | 2 | **active** | 2 | T-9003, T-9004 | session_update § lastAction 维护规则 |
| `music|recommend|plan|ignored_user_pref` | 1 | **candidate** | 2 | T-9003, T-9004 | references/plan.md § 偏好传递 |

## 2. 经验卡明细

### `EXP-MUSIC-PLAN-6721` · active

- 签名：`music|playlist_edit|plan|missing_constraint_check`
- 症状：计划阶段没有回算生成曲目的总时长，导致最终歌单不满足用户给出的总时长约束。
- 根因：plan 阶段缺少对总时长、总数量等硬性约束的回算校验节点。
- 触发条件：query_type=「歌单续写」且 用户给出总时长或总数量约束；排除：纯推荐、只要风格不要数量
- 反例：T-9001, T-9002
- 可证伪预测：在 plan 阶段增加总时长回算节点后，带时长约束的 plan 样本通过率提升 10pp，不带约束的样本通过率不下降。
- 证据：T-1001 @ plan.step[3]; T-1002 @ plan.step[2]; T-1003 @ plan.step[4]; T-1004 @ plan.step[3]; T-1005 @ plan.step[2]

### `EXP-BROWSER-WORKER-3799` · active

- 签名：`browser|web_navigate|worker|verification_failed`
- 症状：当页面上有多个相似的“设置”按钮时，worker 阶段点击了错误的按钮，因而进入了设置页。
- 根因：在页面元素的语义不明确时，worker 阶段没有做二次确认，直接点击了第一个同名按钮。
- 触发条件：query_type=「页面操作」且 页面存在多个相似按钮且当前步骤为点击；排除：页面只有一个明确按钮
- 反例：T-9101, T-9102
- 可证伪预测：在页面存在多个相似按钮的场景中，worker 阶段的通过率提升不少于 10 个百分点；在页面只有一个明确按钮的场景中，worker 阶段的通过率不下降。
- 证据：T-2001 @ worker.step[5]; T-2002 @ worker.step[4]

### `EXP-MUSIC-SESSION_UPDATE-4195` · active

- 签名：`music|recommend|session_update|handoff_loss`
- 症状：第二轮推荐后，会话状态 lastAction 被改写为本轮（第二批）的动作摘要，第一轮（首批）的会话动作记录丢失。
- 根因：session_update 阶段未将 lastAction 视为只读参考，违反「仅作参考、禁止更新、必须完整保留」规则，用本轮动作摘要覆盖了上一轮记录。
- 触发条件：query_type=「歌曲推荐」且 多轮会话中上一轮已有推荐动作（lastAction 非空），本轮再次触发 session_update 维护会话状态时，模型将本轮动作摘要写入 lastAction 并覆盖上一轮记录；排除：无
- 反例：T-9003, T-9004
- 可证伪预测：修复后回放同一多轮推荐场景（首轮、次轮各推送一批歌曲），session_update 输出的 lastAction 与上一轮原文逐字一致，不再出现本轮动作摘要；若仍被覆盖则修复无效。
- 证据：a1b2c3d4e5f6a7b8 @ session_update.lastAction; a1b2c3d4e5f6a7b8 @ session_update.lastAction_rule; a1b2c3d4e5f6a7b8 @ raw_report_excerpt.stage_findings.session_update; T-3002 @ stage_findings.session_update; T-3002 @ raw_report_excerpt

### `EXP-MUSIC-PLAN-2530` · candidate

- 签名：`music|recommend|plan|ignored_user_pref`
- 症状：推荐计划忽略了用户明确的曲风偏好
- 根因：plan 阶段未把用户偏好作为硬条件传递
- 触发条件：query_type=「歌曲推荐」且 用户明确指定曲风偏好；排除：用户未指定偏好
- 反例：T-9003, T-9004
- 可证伪预测：带明确曲风偏好的推荐样本通过率会提高 8 个百分点（+8pp）
- 证据：T-1006 @ plan.step[1]

## 3. 检索注入演示

**music / playlist_edit** — 「帮我把这个歌单续写 30 分钟，风格保持轻快」

- `[5.0]` `EXP-MUSIC-PLAN-6721`：当歌单续写且用户给出总时长或总数量约束时，注意：plan 阶段缺少对总时长、总数量等硬性约束的回算校验节点。；不要忽略这些例外：纯推荐、只要风格不要数量

**music / recommend** — 「推荐些示例歌手的歌」

- `[3.7]` `EXP-MUSIC-SESSION_UPDATE-4195`：当歌曲推荐且多轮会话中上一轮已有推荐动作（lastAction 非空），本轮再次触发 session_update 维护会话状态时，模型将本轮动作摘要写入 lastAction 并覆盖上一轮记录时，注意：session_update 阶段未将 lastAction 视为只读参考，违反「仅作参考、禁止更新、必须完整保留」规则，用本轮动作摘要覆盖了上一轮记录。；不要忽略这些例外：无

**browser / web_navigate** — 「帮我打开设置页面并点击确认按钮」

- `[5.7]` `EXP-BROWSER-WORKER-3799`：当页面操作且页面存在多个相似按钮且当前步骤为点击时，注意：在页面元素的语义不明确时，worker 阶段没有做二次确认，直接点击了第一个同名按钮。；不要忽略这些例外：页面只有一个明确按钮

