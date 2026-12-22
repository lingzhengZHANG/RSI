"""桥接层（P0）：report v2 → 台账一行 jsonl。只搬数据，不改判定。"""

import json
from pathlib import Path

STAGES = ["web_knowledge", "session_context", "plan", "worker", "final", "session_update", "card"]
S1_KEYWORDS = ("安全", "资损", "隐私", "危险操作", "支付", "扣费")


def _read_jsonl(path):
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def make_record_id(trace_id, created_at):
    day = (created_at or "")[:10].replace("-", "") or "00000000"
    return f"L-{day}-{trace_id}"


def derive_severity(report):
    """安全/资损/隐私/危险操作类用规则直接判 S1；其余沿用 rubric 建议。"""
    text = " ".join(str(report.get(k, "")) for k in ("symptom", "root_cause"))
    if report.get("root_cause_type") == "dangerous_action" or any(k in text for k in S1_KEYWORDS):
        return "S1", "rule"
    sev = report.get("severity") if report.get("severity") in ("S1", "S2", "S3", "S4") else "S3"
    return sev, report.get("severity_source") or "rubric"


def to_ledger_record(report, manifest_row=None, feedback=None, report_path="", report_url=""):
    manifest_row = manifest_row or {}
    stage_findings = {}
    raw_sf = report.get("stage_findings") or manifest_row.get("stage_findings") or {}
    for s in STAGES:
        v = raw_sf.get(s, "pass")
        if isinstance(v, dict):
            v = v.get("conclusion", "pass")
        stage_findings[s] = "pass" if v == "pass" else "fail"
    severity, severity_source = derive_severity(report)
    failed_stage = report.get("failed_stage") or next((s for s, v in stage_findings.items() if v == "fail"), "")
    signature = "|".join([
        report.get("domain") or manifest_row.get("domain") or "",
        report.get("skill") or manifest_row.get("skill") or "_",
        failed_stage,
        report.get("root_cause_type") or "other",
    ])
    versions = report.get("versions") or manifest_row.get("versions") or {}
    versions = {k: versions.get(k, "unknown") for k in ("agent", "rubric", "model")}
    fb = feedback or {}
    rec = {
        "record_id": make_record_id(report.get("trace_id", ""), report.get("created_at") or manifest_row.get("created_at", "")),
        "trace_id": report.get("trace_id") or manifest_row.get("trace_id", ""),
        "domain": report.get("domain") or manifest_row.get("domain", ""),
        "skill": report.get("skill") or manifest_row.get("skill", ""),
        "created_at": report.get("created_at") or manifest_row.get("created_at", ""),
        "analyzed_at": report.get("analyzed_at") or manifest_row.get("created_at", ""),
        "versions": versions,
        "failed_stage": failed_stage,
        "stage_findings": stage_findings,
        "severity": severity,
        "severity_source": severity_source,
        "cluster_id": signature,
        "report_path": report_path,
        "report_url": report_url,
        "feedback": fb or None,
        "produced_by": report.get("produced_by") or {"provider": "local"},
    }
    return rec


def build_ledger(reports, manifest_rows, feedback_rows=None, report_paths=None, report_urls=None):
    """幂等：同一 trace 同一天重跑，record_id 不变，不产生重复行。"""
    by_trace = {r.get("trace_id"): r for r in manifest_rows}
    feedback = {f.get("trace_id"): f for f in (feedback_rows or [])}
    report_paths = report_paths or {}
    report_urls = report_urls or {}
    rows = {}
    for rep in reports:
        tid = rep.get("trace_id")
        rec = to_ledger_record(
            rep, by_trace.get(tid), feedback.get(tid),
            report_path=report_paths.get(tid, ""), report_url=report_urls.get(tid, ""),
        )
        # idempotent：按 record_id 覆盖，重跑不翻倍
        rows[rec["record_id"]] = rec
    return sorted(rows.values(), key=lambda r: (r["created_at"], r["trace_id"]))


def write_ledger(records, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return path


def read_feedback(path):
    return _read_jsonl(path)


def read_manifest(path):
    return _read_jsonl(path)