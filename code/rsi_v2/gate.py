"""验证门禁（P2-lite）：经验卡升格注入前的机器检查 + 人工分流。

补上 v1 缺失的关键一环：v1 里 falsifiable_prediction 只是写在卡上的字符串，
没有任何机制去验证它。v2 做「离线能做的那一半」：

1. parse_prediction：把「X 阶段通过率 +10pp，Y 样本不降」解析成结构化指标
   （target_stage / direction / magnitude_pp / guards），解析不出 → 不能自动注入；
2. 反例回归检查：反例 trace 如果出现在台账 badcase 里，说明注入这条经验
   可能把原本做对的样本改坏 —— 直接 BLOCKED；
3. 冲突检查：同 domain+skill+stage 下两张 active 卡指向不同补丁文件 → 人工仲裁。

决策：INJECT（可自动注入）/ NEEDS_HUMAN（证据不足或预测不可解析）/ BLOCKED（反例回归或冲突）。
补丁上线后的复发率验证（verified 升格）需要真实回测数据，此处留出 verify_after_patch 接口。
"""

import re


def parse_prediction(text):
    """「plan 样本通过率 +10pp，不带约束样本不降」→ 结构化 dict；解析不出返回 None。"""
    if not text:
        return None
    m = re.search(r"([a-z_]{3,})[\u4e00-\u9fa5（）() ]{0,12}通过率\s*([+-])\s*(\d+)\s*pp", text or "")
    if not m:
        # 兜底：至少要求「通过率 +Npp」
        m = re.search(r"通过率\s*([+-])\s*(\d+)\s*pp", text or "")
        if not m:
            return None
        stage, sign, num = "", m.group(1), m.group(2)
    else:
        stage, sign, num = m.group(1), m.group(2), m.group(3)
    guards = []
    for seg in re.split(r"[，,;；。]", text):
        seg = seg.strip()
        if re.search(r"(不降|不上升|不变|不受影响|不得下降|无回归)", seg):
            guards.append(seg)
    return {
        "target_stage": stage,
        "direction": "up" if sign == "+" else "down",
        "magnitude_pp": int(num),
        "guards": guards,
    }


def find_conflicts(cards):
    """同 domain+skill+stage 的多张 active 卡指向不同补丁文件 → 返回冲突组。"""
    groups = {}
    for c in cards:
        if c.get("status") not in ("active", "verified"):
            continue
        key = (c.get("domain"), c.get("skill") or "_", c.get("stage"))
        groups.setdefault(key, []).append(c)
    conflicts = []
    for key, group in groups.items():
        files = {((c.get("patch_target") or {}).get("file") or "") for c in group}
        if len(group) > 1 and len(files) > 1:
            conflicts.append({
                "key": "|".join(key),
                "cards": [c["id"] for c in group],
                "patch_files": sorted(f for f in files if f),
                "reason": "同域同技能同阶段的多条 active 经验指向不同补丁文件，需人工仲裁",
            })
    return conflicts


def decide(card, recurrence=None, badcase_traces=None, conflicts=None, min_support=2,
           min_counterexamples=2, today=None):
    """对一张（聚类后的）经验卡给出门禁决策。"""
    reasons = []
    badcase_traces = badcase_traces or set()

    # BLOCKED：S1 / 危险操作经验卡强制人工审核，绝不允许自动注入
    if card.get("root_cause_type") == "dangerous_action" or card.get("severity") == "S1":
        return {"card_id": card["id"], "decision": "NEEDS_HUMAN",
                "reasons": ["S1/危险操作经验卡必须人工审核，禁止自动注入"]}

    # BLOCKED：反例回归 —— 反例样本现在出现在 badcase 台账里
    regressed = [t for t in card.get("counterexamples", []) if t in badcase_traces]
    if regressed:
        return {"card_id": card["id"], "decision": "BLOCKED",
                "reasons": [f"反例回归：{','.join(regressed)} 已变成 badcase，注入此经验有把对改错的风险"]}
    if any(conflict and card["id"] in conflict["cards"] for conflict in (conflicts or [])):
        return {"card_id": card["id"], "decision": "BLOCKED", "reasons": ["与其他 active 经验冲突，待人工仲裁"]}

    # NEEDS_HUMAN：证据不足 / 预测不可解析 / TTL 到期
    if int(card.get("support_count", 1)) < min_support:
        reasons.append(f"复现不足（{card.get('support_count')} < {min_support}）")
    if len(card.get("counterexamples", [])) < min_counterexamples:
        reasons.append(f"反例不足（{len(card.get('counterexamples', []))} < {min_counterexamples}）")
    pred = parse_prediction(card.get("falsifiable_prediction", ""))
    if pred is None:
        reasons.append("可证伪预测无法解析为结构化指标")
    if today and card.get("created_at") and card.get("ttl_days"):
        from datetime import date
        try:
            created = date.fromisoformat(str(card["created_at"])[:10])
            if (date.fromisoformat(today) - created).days > int(card["ttl_days"]):
                reasons.append("TTL 到期待复审")
        except ValueError:
            pass
    if reasons:
        return {"card_id": card["id"], "decision": "NEEDS_HUMAN", "reasons": reasons,
                "prediction": pred}

    return {"card_id": card["id"], "decision": "INJECT", "reasons": [],
            "prediction": pred,
            "recurrence": (recurrence or {}).get(card.get("signature", ""), {}).get("count", 0)}


def verify_after_patch(card, before_stats, after_stats):
    """补丁上线后的复发率验证接口（P2 真回测时实现）。

    before_stats / after_stats: {"metric": 通过率, "guard_metric": 守卫指标通过率}
    返回 True → 卡升格 verified；False → 回滚并复审。
    """
    pred = parse_prediction(card.get("falsifiable_prediction", ""))
    if not pred or not before_stats or not after_stats:
        return False
    if pred["direction"] == "up":
        ok = (after_stats["metric"] - before_stats["metric"]) * 100 >= pred["magnitude_pp"]
    else:
        ok = (after_stats["metric"] - before_stats["metric"]) * 100 <= -pred["magnitude_pp"]
    if not ok:
        return False
    if pred["guards"]:  # 有守卫条款时必须提供守卫指标的基线与补后值，缺任一即视为未验证
        if "guard_metric" not in before_stats or "guard_metric" not in after_stats:
            return False
        if (after_stats["guard_metric"] - before_stats["guard_metric"]) * 100 < -1.0:
            return False
    return True
