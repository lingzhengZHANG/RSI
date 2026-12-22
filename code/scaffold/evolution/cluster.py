"""按失败签名聚类、找反例、判定升格。"""

from collections import defaultdict


def _merge_evidence(cards, limit=5):
    seen, out = set(), []
    for card in cards:
        for ev in card.get("evidence", []):
            key = (ev.get("trace_id"), ev.get("anchor"))
            if key in seen:
                continue
            seen.add(key)
            out.append(ev)
            if len(out) >= limit:
                return out
    return out


def find_counterexamples(card, passes, min_needed, max_count=5):
    """同域、同 skill、同阶段，但该阶段通过的样本。"""
    stage = card["stage"]
    found = []
    for row in passes:
        if row.get("domain") != card["domain"]:
            continue
        if card.get("skill") and row.get("skill") != card["skill"]:
            continue
        sf_val = (row.get("stage_findings") or {}).get(stage)
        # stage_findings 的值可能是字符串 "pass" 或 dict {"conclusion": "pass"}，
        # 统一规整后再判断，避免 dict != "pass" 恒真导致反例静默漏掉。
        if isinstance(sf_val, dict):
            sf_val = sf_val.get("conclusion", sf_val.get("result", "pass"))
        if str(sf_val).lower() != "pass":
            continue
        trace_id = row.get("trace_id")
        if trace_id and trace_id not in found:
            found.append(trace_id)
        if len(found) >= max_count:
            break
    return found, len(found) >= min_needed


def cluster_candidates(cards, passes, min_support=2, min_counterexamples=2):
    groups = defaultdict(list)
    for card in cards:
        groups[card["signature"]].append(card)

    clusters = []
    for signature, group in groups.items():
        base = dict(group[0])
        trace_ids = []
        for card in group:
            for ev in card.get("evidence", []):
                tid = ev.get("trace_id")
                if tid and tid not in trace_ids:
                    trace_ids.append(tid)
        base["support_count"] = len(trace_ids) or 1
        base["evidence"] = _merge_evidence(group)
        base["notes"] = list(base.get("notes") or [])

        counterexamples, enough = find_counterexamples(
            base, passes, min_counterexamples
        )
        base["counterexamples"] = counterexamples

        if base["support_count"] >= min_support and enough:
            base["status"] = "active"
        else:
            base["status"] = "candidate"
            if not enough:
                note = "counterexample_insufficient"
                if note not in base["notes"]:
                    base["notes"].append(note)

        clusters.append(
            {
                "signature": signature,
                "support_count": base["support_count"],
                "sample_traces": trace_ids[:50],
                "counterexamples": counterexamples,
                "status": base["status"],
                "card": base,
            }
        )
    clusters.sort(key=lambda c: (-c["support_count"], c["signature"]))
    return clusters
