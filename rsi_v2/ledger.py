"""台账（P0）：report v2 → 一行 jsonl。幂等追加 + 反馈合并 + 签名复发追踪。

相对 v1（rsi_loop/bridge.py）的增强：
1. 台账是「只追加的持续资产」：append 是读-合-写，跨天运行不丢历史行（v1 每次全量覆盖）；
2. record_id 幂等（同 trace 同日不翻倍，不同日产生新行并计入复发）；
3. 签名复发追踪：signature → 出现日期集合 + 复发次数，直接供门禁和周报用。
"""

import json
from pathlib import Path

from severity import derive_severity

STAGES = ["web_knowledge", "session_context", "plan", "worker", "final", "session_update", "card"]


def signature_of(domain, skill, failed_stage, root_cause_type):
    return f"{domain}|{skill or '_'}|{failed_stage}|{root_cause_type or 'other'}"


def make_record_id(trace_id, created_at):
    day = (created_at or "")[:10].replace("-", "") or "00000000"
    return f"L-{day}-{trace_id}"


def to_record(report, manifest_row=None, feedback=None, report_path="", report_url=""):
    manifest_row = manifest_row or {}
    raw_sf = report.get("stage_findings") or manifest_row.get("stage_findings") or {}
    stage_findings = {}
    for s in STAGES:
        v = raw_sf.get(s, "pass")
        if isinstance(v, dict):
            v = v.get("conclusion", "pass")
        stage_findings[s] = "pass" if str(v).lower() == "pass" else "fail"
    severity, severity_source, rule_note = derive_severity(report)
    failed_stage = report.get("failed_stage") or next((s for s, v in stage_findings.items() if v == "fail"), "")
    versions = report.get("versions") or manifest_row.get("versions") or {}
    versions = {k: versions.get(k, "unknown") for k in ("agent", "rubric", "model")}
    rec = {
        "record_id": make_record_id(report.get("trace_id", ""), report.get("created_at") or manifest_row.get("created_at", "")),
        "trace_id": report.get("trace_id") or manifest_row.get("trace_id", ""),
        "domain": report.get("domain") or manifest_row.get("domain", ""),
        "skill": report.get("skill") or manifest_row.get("skill", ""),
        "created_at": report.get("created_at") or manifest_row.get("created_at", ""),
        "analyzed_at": report.get("analyzed_at") or "",
        "versions": versions,
        "conclusion": report.get("conclusion", "fail"),
        "failed_stage": failed_stage,
        "stage_findings": stage_findings,
        "root_cause_type": report.get("root_cause_type") or "other",
        "severity": severity,
        "severity_source": severity_source,
        "severity_rule_note": rule_note,
        "signature": signature_of(
            report.get("domain") or manifest_row.get("domain", ""),
            report.get("skill") or manifest_row.get("skill", ""),
            failed_stage,
            report.get("root_cause_type"),
        ),
        "report_path": report_path,
        "report_url": report_url,
        "feedback": feedback or None,
        "produced_by": report.get("produced_by") or {"provider": "unknown"},
        "source": report.get("source", "analysis_agent"),  # analysis_agent | synthetic_demo
    }
    return rec


def read_jsonl(path):
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


class Ledger:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.rows = {r["record_id"]: r for r in read_jsonl(self.path)}

    def merge(self, records):
        """幂等合并：同 record_id 覆盖（新值优先），不同 record_id 追加。"""
        for rec in records:
            self.rows[rec["record_id"]] = rec
        return len(self.rows)

    def save(self):
        ordered = sorted(self.rows.values(), key=lambda r: (r["created_at"], r["trace_id"]))
        with self.path.open("w", encoding="utf-8") as f:
            for r in ordered:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return ordered

    def recurrence(self):
        """签名复发：{signature: {"dates": [...], "count": n, "traces": [...]}}。"""
        out = {}
        for r in self.rows.values():
            sig = r.get("signature", "")
            d = out.setdefault(sig, {"dates": set(), "count": 0, "traces": []})
            d["dates"].add((r.get("created_at") or "")[:10])
            d["count"] += 1
            if r["trace_id"] not in d["traces"]:
                d["traces"].append(r["trace_id"])
        for sig, d in out.items():
            d["dates"] = sorted(x for x in d["dates"] if x)
        return out

    def badcase_traces(self):
        return {r["trace_id"] for r in self.rows.values()}

    def stats(self):
        by_sev, by_sig = {}, {}
        for r in self.rows.values():
            by_sev[r["severity"]] = by_sev.get(r["severity"], 0) + 1
            by_sig[r["signature"]] = by_sig.get(r["signature"], 0) + 1
        return {"total": len(self.rows), "by_severity": by_sev, "by_signature": by_sig}
