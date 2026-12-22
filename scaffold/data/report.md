# 经验积累周报（骨架示例）

- 经验卡总数：3
- 状态 `active`：2
- 状态 `candidate`：1

## Top clusters

| 签名 | 复现次数 | 状态 | 反例数 |
|---|---|---|---|
| `music|playlist_edit|plan|missing_constraint_check` | 5 | active | 2 |
| `browser|web_navigate|worker|verification_failed` | 2 | active | 2 |
| `music|recommend|plan|ignored_user_pref` | 1 | candidate | 1 |

## 待人工审核（candidate）

- `EXP-MUSIC-PLAN-2530` 推荐计划忽略了用户明确的曲风偏好（music|recommend|plan|ignored_user_pref）
