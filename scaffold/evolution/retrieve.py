"""按 domain + skill + query 检索经验。"""

import re


def _bigrams(text):
    text = re.sub(r"\s+", "", text or "")
    if len(text) < 2:
        return set()
    return {text[i : i + 2] for i in range(len(text) - 1)}


def _trigger_text(card):
    trigger = card.get("trigger") or {}
    parts = [
        trigger.get("query_type", ""),
        trigger.get("condition", ""),
        card.get("symptom", ""),
    ]
    return " ".join(parts)


def score_card(card, domain, skill, query):
    if card.get("status") not in ("active", "verified"):
        return 0.0
    scope = card.get("scope", "skill")
    if scope != "global" and card.get("domain") != domain:
        return 0.0
    if scope == "skill" and card.get("skill") != skill:
        return 0.0

    score = 0.0
    if card.get("status") == "verified":
        score += 2.0
    if card.get("skill") == skill:
        score += 3.0
    overlap = _bigrams(query) & _bigrams(_trigger_text(card))
    score += min(len(overlap) * 0.5, 4.0)
    score += min(int(card.get("support_count", 1)) * 0.1, 2.0)
    return round(score, 2)


def retrieve(cards, domain, skill, query, top_k=3):
    scored = []
    for card in cards:
        s = score_card(card, domain, skill, query)
        if s > 0:
            scored.append((s, card))
    scored.sort(key=lambda x: (-x[0], -int(x[1].get("support_count", 1))))
    return scored[:top_k]


def format_injection(card):
    trigger = card.get("trigger") or {}
    return (
        f"当{trigger.get('query_type', '相关场景')}且{trigger.get('condition', '满足条件')}时，"
        f"注意：{card.get('root_cause', '')}；"
        f"不要忽略这些例外：{'、'.join(trigger.get('exclude', [])) or '无'}"
    )
