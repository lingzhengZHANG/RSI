"""report v2 契约强校验（rsi_v2）。

相对 rsi_loop/validate.py（v1）的增强：
1. 一致性检查：failed_stage 必须真的是 stage_findings 里的 fail 段；conclusion=fail 必须给 failed_stage；
2. evidence 必须能对上 failed_stage（锚点以失败阶段开头，或 trace 一致）；
3. versions 三元组、severity 词表、trigger.exclude 必须是列表；
4. 根因受控词表 + root_cause_type 与 failed_stage 同段校验（repair_hints 至少一条指向 failed_stage）。
"""

STAGES = ["web_knowledge", "session_context", "plan", "worker", "final", "session_update", "card"]
ROOT_CAUSE_TYPES = {
    "missing_constraint_check", "missing_context", "wrong_tool_args", "tool_error_unhandled",
    "hallucinated_fact", "ignored_user_pref", "premature_stop", "verification_failed",
    "handoff_loss", "dangerous_action", "other",
}
SEVERITIES = ("S1", "S2", "S3", "S4")
SEVERITY_SOURCES = ("rule", "rubric", "human")


def _stage_value(v):
    if isinstance(v, dict):
        return (v.get("conclusion") or "pass").lower()
    return str(v or "pass").lower()


def validate_report_v2(r):
    """返回错误列表；空列表 = 通过。"""
    errs = []
    if not isinstance(r, dict):
        return ["不是 JSON 对象"]
    for k in ("trace_id", "domain", "failed_stage", "root_cause_type", "symptom", "root_cause",
              "evidence", "trigger", "falsifiable_prediction"):
        if not r.get(k):
            errs.append(f"缺少字段 {k}")
    if errs:
        return errs  # 缺基础字段时不再深查，避免误报连片

    failed = r["failed_stage"]
    if failed not in STAGES:
        errs.append(f"failed_stage 非法: {failed}")
    if r["root_cause_type"] not in ROOT_CAUSE_TYPES:
        errs.append(f"root_cause_type 不在受控词表: {r['root_cause_type']}")

    # 一致性 1：failed_stage 必须真是 fail 的段
    sf = r.get("stage_findings") or {}
    if sf:
        if _stage_value(sf.get(failed)) == "pass":
            errs.append(f"矛盾：failed_stage={failed} 但 stage_findings[{failed}]=pass")
        if r.get("conclusion") not in ("", "fail"):
            errs.append(f"conclusion 应为 fail（有 failed_stage），实际: {r.get('conclusion')}")
        fail_stages = [s for s in STAGES if _stage_value(sf.get(s)) == "fail" and s != failed]
        verdict = r.get("stage_verdict") or {}
        unattributed = [s for s in fail_stages
                        if str(verdict.get(s, "fail")).lower() not in ("cascade", "own_error", "pass")]
        if unattributed:
            errs.append(f"矛盾：{','.join(unattributed)} 也判 fail 但未在归因中标 cascade/own_error")

    # 一致性 2：evidence 必须对得上 failed_stage
    ev = r.get("evidence") or []
    if not ev:
        errs.append("evidence 为空")
    else:
        covered = False
        for i, item in enumerate(ev):
            if not (isinstance(item, dict) and item.get("trace_id") and item.get("anchor") and item.get("quote")):
                errs.append(f"evidence[{i}] 缺少 trace_id/anchor/quote")
                continue
            anchor = str(item.get("anchor", ""))
            if anchor.startswith(failed + ".") or anchor == failed or item.get("trace_id") == r["trace_id"]:
                covered = True
        if not covered:
            errs.append(f"evidence 没有一条锚定 failed_stage={failed} 或本 trace")

    # trigger 结构
    trig = r.get("trigger") or {}
    if not isinstance(trig, dict) or not trig.get("condition"):
        errs.append("trigger.condition 缺失")
    elif not isinstance(trig.get("exclude", []), list):
        errs.append("trigger.exclude 必须是列表")

    # 补丁目标 + 至少一条 hint 指向失败阶段
    hints = r.get("repair_hints") or []
    target = (hints[0].get("target") if hints and isinstance(hints[0], dict) else None) or r.get("patch_target") or {}
    if not target.get("file"):
        errs.append("缺少补丁目标文件（repair_hints[0].target.file 或 patch_target.file）")
    hint_stages = [h.get("stage") for h in hints if isinstance(h, dict) and h.get("stage")]
    if hints and hint_stages and failed not in hint_stages:
        errs.append(f"repair_hints 未指向失败阶段 {failed}: {hint_stages}")

    # 版本三元组
    v = r.get("versions") or {}
    for k in ("agent", "rubric", "model"):
        if not v.get(k):
            errs.append(f"versions.{k} 缺失")

    # severity
    if r.get("severity") and r["severity"] not in SEVERITIES:
        errs.append(f"severity 非法: {r['severity']}")
    if r.get("severity_source") and r["severity_source"] not in SEVERITY_SOURCES:
        errs.append(f"severity_source 非法: {r['severity_source']}")
    return errs


def validate_ledger_record(rec):
    errs = []
    for k in ("record_id", "trace_id", "domain", "created_at", "versions", "failed_stage",
              "stage_findings", "severity", "severity_source", "signature", "report_path"):
        if not rec.get(k):
            errs.append(f"缺少字段 {k}")
    if rec.get("severity") not in SEVERITIES:
        errs.append(f"severity 非法: {rec.get('severity')}")
    if rec.get("severity_source") not in SEVERITY_SOURCES:
        errs.append(f"severity_source 非法: {rec.get('severity_source')}")
    v = rec.get("versions") or {}
    for k in ("agent", "rubric", "model"):
        if not v.get(k):
            errs.append(f"versions.{k} 缺失")
    return errs
