"""内置 local worker：把「清单 + 原始报告」确定性合成为理想 report v2。

定位：swarm 的兜底执行者（不调用任何外部模型）。三家 CLI 均未登录时，
用它也能把 RSI 闭环（report v2 → 台账 → 经验卡 → 周报）完整跑通。
"""

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent                      # project4test/rsi_loop
PROJECT4TEST = ROOT.parent
RSI_ROOT = PROJECT4TEST.parent
SCAFFOLD_SAMPLE_REPORTS = PROJECT4TEST / "scaffold" / "sample_data" / "reports"
ANALYSIS_RESULT = RSI_ROOT / "auto_analysis_demo" / "data" / "analysis_result"
MANIFEST_PATH = ROOT / "dataset" / "manifest.jsonl"

CST = timezone(timedelta(hours=8))
STAGES = ["web_knowledge", "session_context", "plan", "worker", "final", "session_update", "card"]


def _read_jsonl(path):
    rows = []
    with Path(path).open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _load_sample_report(trace_id):
    p = SCAFFOLD_SAMPLE_REPORTS / f"{trace_id}.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return None


def _load_sample_case_raw():
    """auto_analysis_demo 里的真实脱敏分析产物（外层包装 + report）。"""
    for p in sorted(ANALYSIS_RESULT.glob("*music_d2mdjdnvsg5x6e49.json")):
        return json.loads(p.read_text(encoding="utf-8"))
    return None


def _stage_findings_from_report(raw_report):
    """把 auto_analysis_demo 的 7 段结构压成 pass/fail 字典。"""
    out = {}
    for stage in STAGES:
        node = (raw_report.get("stage_findings") or {}).get(stage) or {}
        out[stage] = "pass" if node.get("conclusion") == "pass" else "fail"
    return out


def _base_v2(manifest_row, seed, failed_stage, root_cause_type, symptom, root_cause,
             evidence, trigger, repair_hints, prediction, severity="S2"):
    stage_findings = manifest_row.get("stage_findings") or seed.get("stage_findings") or {}
    verdict = {}
    for stage in STAGES:
        v = stage_findings.get(stage, "pass")
        if stage == failed_stage:
            verdict[stage] = "own_error"
        else:
            verdict[stage] = "pass" if v == "pass" else "cascade"
    return {
        "schema_version": "report-v2",
        "trace_id": manifest_row.get("trace_id", ""),
        "domain": manifest_row.get("domain") or seed.get("domain") or "",
        "skill": manifest_row.get("skill") or seed.get("skill") or "",
        "query_type": manifest_row.get("query_type") or (seed.get("trigger") or {}).get("query_type") or "",
        "created_at": manifest_row.get("created_at") or seed.get("created_at") or "",
        "analyzed_at": manifest_row.get("created_at") or "",
        "versions": manifest_row.get("versions") or {"agent": "unknown", "rubric": "unknown", "model": "unknown"},
        "conclusion": "fail",
        "failed_stage": failed_stage,
        "stage_findings": {s: stage_findings.get(s, "pass") for s in STAGES},
        "stage_verdict": verdict,
        "root_cause_type": root_cause_type,
        "symptom": symptom,
        "root_cause": root_cause,
        "evidence": evidence,
        "trigger": trigger,
        "repair_hints": repair_hints,
        "falsifiable_prediction": prediction,
        "severity": manifest_row.get("severity") or severity,
        "severity_source": "rubric",
        "deterministic_hits": [],
    }


def synthesize_sample_case(manifest_row):
    """王力宏真实样例（d2mdjdnvsg5x6e49）：从原始 report 映射为符合契约的 report v2。"""
    raw = _load_sample_case_raw() or {}
    rep = raw.get("report") or {}
    su = ((rep.get("stage_findings") or {}).get("session_update") or {}).get("details") or {}
    quote = su.get("key_diffs") or "lastAction 被改写为本轮动作摘要，违反『禁止更新、必须完整保留』"
    row = dict(manifest_row)
    row.setdefault("created_at", "2026-12-15T10:00:00+08:00")
    report = _base_v2(
        row, {}, "session_update", "handoff_loss",
        "上一轮 lastAction 被本轮动作摘要覆盖，多轮上下文丢失",
        "session_update 把『仅作参考』的 lastAction 当成本轮要维护的字段，用本轮摘要覆盖了上一轮动作记录",
        [{"trace_id": "d2mdjdnvsg5x6e49", "anchor": "session_update.lastAction", "quote": quote}],
        {"query_type": "歌曲推荐", "condition": "多轮会话且上一轮已有 lastAction", "exclude": ["单轮会话"]},
        [{"stage": "session_update",
          "target": {"type": "prompt", "file": "references/session-update.md", "section": "lastAction 维护规则"},
          "action": "明确 lastAction 仅作参考、必须逐字保留上一轮原文，并补正反例"}],
        "多轮样本 session_update 通过率 +10pp，单轮样本不降",
    )
    report["query"] = rep.get("query", "")
    report["raw_root_cause"] = rep.get("root_cause", "")
    report["recommendations"] = rep.get("recommendations") or []
    report["source_report"] = "auto_analysis_demo/data/analysis_result/20261215_music_d2mdjdnvsg5x6e49.json"
    return report


def synthesize_t3002(manifest_row):
    """同签名第二条（理想合成），用于演示「复现达到 min_support 后升格 active」。"""
    report = _base_v2(
        manifest_row, {}, "session_update", "handoff_loss",
        "多轮推荐场景 lastAction 再次被本轮摘要覆盖",
        "session_update 未把 lastAction 当作只读字段，第二轮推荐时覆盖了第一轮动作记录",
        [{"trace_id": "T-3002", "anchor": "session_update.lastAction",
          "quote": "上一轮 lastAction 为『推送 11 首』，本轮被覆盖为『推荐 10 首』摘要"}],
        {"query_type": "歌曲推荐", "condition": "多轮会话且上一轮已有 lastAction", "exclude": ["单轮会话"]},
        [{"stage": "session_update",
          "target": {"type": "prompt", "file": "references/session-update.md", "section": "lastAction 维护规则"},
          "action": "lastAction 只读继承，不允许用本轮输出改写"}],
        "多轮样本 session_update 通过率 +10pp，单轮样本不降",
    )
    report["query"] = "再推荐一些王力宏的经典歌曲"
    return report


def synthesize_from_seed(manifest_row, seed):
    """T-1001 ~ T-2002：把 scaffold 里的种子 report 补齐为 report v2 字段。"""
    hint0 = (seed.get("repair_hints") or [{}])[0]
    failed_stage = seed.get("failed_stage")
    return _base_v2(
        manifest_row, seed, failed_stage, seed.get("root_cause_type") or "other",
        seed.get("symptom") or "", seed.get("root_cause") or "",
        seed.get("evidence") or [],
        seed.get("trigger") or {"query_type": manifest_row.get("query_type") or "", "condition": "同签名场景", "exclude": []},
        seed.get("repair_hints") or [],
        seed.get("falsifiable_prediction") or "",
    ) if hint0 is not None else None


def build_tasks(manifest_path=MANIFEST_PATH):
    """读取清单里所有 badcase，组装成 swarm 任务（每个任务 = 一份理想 report v2）。"""
    manifest = _read_jsonl(manifest_path)
    tasks = []
    for row in manifest:
        if row.get("outcome", "badcase") != "badcase":
            continue
        tid = row["trace_id"]
        seed = _load_sample_report(tid) or {}
        raw = None
        if tid == "d2mdjdnvsg5x6e49":
            raw = _load_sample_case_raw()
        brief = {
            "trace_id": tid,
            "domain": row.get("domain"),
            "skill": row.get("skill"),
            "query_type": row.get("query_type"),
            "created_at": row.get("created_at"),
            "versions": row.get("versions"),
            "severity": row.get("severity"),
            "stage_findings": row.get("stage_findings"),
            "seed_report": seed,
            "raw_report_excerpt": (raw or {}).get("report") and {
                "conclusion": raw["report"].get("conclusion"),
                "query": raw["report"].get("query"),
                "root_cause": raw["report"].get("root_cause"),
                "recommendations": raw["report"].get("recommendations"),
                "stage_findings": {k: (v or {}).get("conclusion") for k, v in (raw["report"].get("stage_findings") or {}).items()},
            },
        }
        tasks.append({
            "task_id": tid,
            "kind": "report_v2",
            "trace_id": tid,
            "domain": row.get("domain"),
            "skill": row.get("skill"),
            "manifest_row": row,
            "seed_report": seed,
            "brief": brief,
        })
    return tasks


def synthesize(task):
    """local worker 入口：输入任务，输出 report v2 dict。"""
    row = task["manifest_row"]
    tid = task["trace_id"]
    if tid == "d2mdjdnvsg5x6e49":
        return synthesize_sample_case(row)
    if tid == "T-3002":
        return synthesize_t3002(row)
    seed = task.get("seed_report")
    if seed and seed.get("failed_stage") and seed.get("evidence"):
        return synthesize_from_seed(row, seed)
    # 没有种子报告时，从清单字段构造一份最小可用 report v2
    failed = next((s for s, v in (row.get("stage_findings") or {}).items() if v == "fail"), "unknown")
    return _base_v2(
        row, {}, failed, "other",
        f"{failed} 阶段未通过", f"{failed} 阶段执行不符合规则",
        [{"trace_id": tid, "anchor": f"{failed}.output", "quote": f"{failed} 阶段判定为 fail"}],
        {"query_type": row.get("query_type") or "未明确", "condition": "同签名场景", "exclude": []},
        [{"stage": failed, "target": {"type": "prompt", "file": f"references/{failed}.md", "section": "默认规则"}, "action": "补充校验"}],
        f"{failed} 阶段相关样本通过率提升",
    )