"""进化层：提取 → 聚类 → 反例 → 三层库 + 生命周期治理。

提取/聚类/存储复用 scaffold/evolution（已验证，不重写）；
v2 新增 lifecycle：TTL 复审标记、同签名合并、零命中降权记录。
"""

import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCAFFOLD = HERE.parent / "scaffold"
sys.path.insert(0, str(SCAFFOLD))

from evolution.extract import extract_all  # noqa: E402
from evolution.cluster import cluster_candidates  # noqa: E402
from evolution.store import ExperienceStore  # noqa: E402
from severity import derive_severity  # noqa: E402


def run_evolution(reports, passes, out_dir, ttl_days=90):
    cards, rejected = extract_all(reports, ttl_days=ttl_days)
    # 让经验卡 severity 与台账一致：用规则引擎推导的最终值，而非 report 建议值
    # （dangerous_action 等会被 derive_severity 直判 S1，report 里可能只写建议 S3）
    for card in cards:
        report = next((r for r in reports if r.get("trace_id") in
                       [e.get("trace_id") for e in card.get("evidence", [])]), None)
        if report is not None:
            sev, _src, _note = derive_severity(report)
            card["severity"] = sev
    clusters = cluster_candidates(cards, passes, min_support=2, min_counterexamples=2)
    store = ExperienceStore(out_dir)
    stored = [store.upsert(c["card"]) for c in clusters]
    return cards, rejected, clusters, stored, store


def apply_lifecycle(cards, store, today=None, hit_counts=None):
    """就地治理经验库并返回治理动作列表。

    - TTL 到期：status → expired_review（保留内容，禁止注入，等人工复审）；
    - 连续零命中（hit_counts 提供）：active → dormant（降权，不再参与检索）；
    - 同签名重复卡：由 ExperienceStore.upsert 天然幂等合并，此处只汇报。
    """
    today = date.fromisoformat(today) if isinstance(today, str) else (today or date.today())
    actions = []
    for card in cards:
        notes = card.get("notes") or []

        # TTL 复审
        try:
            created = date.fromisoformat(str(card.get("created_at", ""))[:10])
            ttl = int(card.get("ttl_days") or 90)
            if (today - created).days > ttl and card.get("status") in ("active", "verified"):
                card["status"] = "expired_review"
                if "ttl_expired" not in notes:
                    notes.append("ttl_expired")
                actions.append({"card": card["id"], "action": "ttl_expired",
                                "detail": f"created {card['created_at']}，TTL {ttl} 天，停止注入待复审"})
        except (ValueError, TypeError):
            pass

        # 零命中降权（需要外部提供近 30 天检索命中统计）
        hits = (hit_counts or {}).get(card["id"])
        if hits == 0 and card.get("status") == "active":
            card["status"] = "dormant"
            if "zero_hits_downgraded" not in notes:
                notes.append("zero_hits_downgraded")
            actions.append({"card": card["id"], "action": "downgrade_dormant",
                            "detail": "连续零命中，降权（不参与检索，保留等待复发）"})

        card["notes"] = notes
        # 回写落盘
        path = store.root / (card.get("scope", "skill")) / f"{card['id']}.json"
        if path.exists():
            import json
            path.write_text(json.dumps(card, ensure_ascii=False, indent=2), encoding="utf-8")
    return actions
