"""从分析报告提取候选经验卡。"""

import hashlib
from datetime import date

# 受控词表：根因类型不允许自由发挥
ROOT_CAUSE_TYPES = {
    "missing_constraint_check",
    "missing_context",
    "wrong_tool_args",
    "tool_error_unhandled",
    "hallucinated_fact",
    "ignored_user_pref",
    "premature_stop",
    "verification_failed",
    "handoff_loss",
    "dangerous_action",
    "other",
}


def signature_of(domain, skill, stage, root_cause_type):
    return f"{domain}|{skill or '_'}|{stage}|{root_cause_type}"


def make_card_id(domain, stage, signature):
    num = int(hashlib.sha1(signature.encode("utf-8")).hexdigest(), 16) % 10000
    return f"EXP-{domain.upper()}-{stage.upper()}-{num:04d}"


def extract_candidate(report, ttl_days=90):
    """返回 (card, None) 或 (None, 拒收原因)。"""
    domain = report.get("domain")
    stage = report.get("failed_stage")
    evidence = report.get("evidence") or []
    if not domain or not stage:
        return None, "缺少 domain 或 failed_stage"
    if not evidence:
        return None, "缺少证据锚点"
    for item in evidence:
        if not (item.get("trace_id") and item.get("anchor") and item.get("quote")):
            return None, "证据锚点字段不完整"

    skill = report.get("skill") or ""
    root_cause_type = report.get("root_cause_type") or "other"
    if root_cause_type not in ROOT_CAUSE_TYPES:
        root_cause_type = "other"
    signature = signature_of(domain, skill, stage, root_cause_type)

    hints = report.get("repair_hints") or []
    target = {}
    if hints and isinstance(hints[0], dict):
        target = hints[0].get("target") or {}
    if not target:
        target = report.get("patch_target") or {}
    if not target.get("file"):
        return None, "缺少补丁目标文件"

    trigger = report.get("trigger") or {}
    trigger = {
        "query_type": trigger.get("query_type") or report.get("query_type") or "未明确",
        "condition": trigger.get("condition") or "未明确",
        "exclude": trigger.get("exclude") or [],
    }

    card = {
        "id": make_card_id(domain, stage, signature),
        "domain": domain,
        "scope": "skill",
        "skill": skill,
        "stage": stage,
        "signature": signature,
        "root_cause_type": root_cause_type,
        "severity": report.get("severity") if report.get("severity") in ("S1", "S2", "S3", "S4") else None,
        "trigger": trigger,
        "symptom": report.get("symptom") or "",
        "evidence": evidence,
        "root_cause": report.get("root_cause") or "",
        "patch_target": {
            "type": target.get("type") or "prompt",
            "file": target.get("file"),
            "section": target.get("section") or "",
        },
        "counterexamples": [],
        "falsifiable_prediction": report.get("falsifiable_prediction") or "",
        "support_count": 1,
        "status": "candidate",
        "created_at": report.get("created_at") or date.today().isoformat(),
        "ttl_days": ttl_days,
        "notes": [],
    }
    return card, None


def extract_all(reports, ttl_days=90):
    cards, rejected = [], []
    for report in reports:
        card, reason = extract_candidate(report, ttl_days=ttl_days)
        if card:
            cards.append(card)
        else:
            rejected.append({"trace_id": report.get("trace_id", ""), "reason": reason})
    return cards, rejected
