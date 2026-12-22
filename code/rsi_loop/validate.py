"""report v2 的最小校验器（纯标准库）。"""

STAGES = ["web_knowledge", "session_context", "plan", "worker", "final", "session_update", "card"]
ROOT_CAUSE_TYPES = {
    "missing_constraint_check", "missing_context", "wrong_tool_args", "tool_error_unhandled",
    "hallucinated_fact", "ignored_user_pref", "premature_stop", "verification_failed",
    "handoff_loss", "other",
}


def validate_report_v2(r):
    """返回错误列表；空列表 = 通过。"""
    errs = []
    if not isinstance(r, dict):
        return ["不是 JSON 对象"]
    for k in ("trace_id", "domain", "failed_stage", "root_cause_type", "symptom", "root_cause",
              "evidence", "trigger", "falsifiable_prediction"):
        if not r.get(k):
            errs.append(f"缺少字段 {k}")
    if r.get("failed_stage") and r["failed_stage"] not in STAGES:
        errs.append(f"failed_stage 非法: {r['failed_stage']}")
    if r.get("root_cause_type") and r["root_cause_type"] not in ROOT_CAUSE_TYPES:
        errs.append(f"root_cause_type 不在受控词表: {r['root_cause_type']}")
    ev = r.get("evidence") or []
    if not ev:
        errs.append("evidence 为空")
    else:
        for i, item in enumerate(ev):
            if not (isinstance(item, dict) and item.get("trace_id") and item.get("anchor") and item.get("quote")):
                errs.append(f"evidence[{i}] 缺少 trace_id/anchor/quote")
    trig = r.get("trigger") or {}
    if not isinstance(trig, dict) or not trig.get("condition"):
        errs.append("trigger.condition 缺失")
    hints = r.get("repair_hints") or []
    target = (hints[0].get("target") if hints and isinstance(hints[0], dict) else None) or r.get("patch_target") or {}
    if not target.get("file"):
        errs.append("缺少补丁目标文件（repair_hints[0].target.file 或 patch_target.file）")
    return errs


def validate_ledger_record(rec):
    errs = []
    for k in ("record_id", "trace_id", "domain", "created_at", "versions", "failed_stage",
              "stage_findings", "severity", "severity_source", "report_path"):
        if not rec.get(k):
            errs.append(f"缺少字段 {k}")
    if rec.get("severity") not in ("S1", "S2", "S3", "S4"):
        errs.append(f"severity 非法: {rec.get('severity')}")
    if rec.get("severity_source") not in ("rule", "rubric", "human"):
        errs.append(f"severity_source 非法: {rec.get('severity_source')}")
    v = rec.get("versions") or {}
    for k in ("agent", "rubric", "model"):
        if not v.get(k):
            errs.append(f"versions.{k} 缺失")
    return errs