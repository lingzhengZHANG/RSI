"""rsi_v2 一键全流程。

    python3 pipeline.py                 # 全流程
    python3 pipeline.py --strict        # 任一步骤失败则以非零码退出（给 CI/定时任务用）
    python3 pipeline.py --reports-dir <dir>   # 换分析产物投放目录

流程：ingest → validate → ledger → evolve(提取/聚类/反例/入库)
      → lifecycle(治理) → gate(门禁) → inject(注入块) → report(周报+summary)
每步独立 try/except：单条 report 校验失败进 rejected，单步失败不影响后续步骤。
"""

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "scaffold"))

from contract import validate_report_v2, validate_ledger_record  # noqa: E402
from ledger import Ledger, to_record, read_jsonl  # noqa: E402
from evolve import run_evolution, apply_lifecycle  # noqa: E402
from gate import decide, find_conflicts  # noqa: E402
from inject import render_injection  # noqa: E402
import report as weekly  # noqa: E402

TODAY = time.strftime("%Y-%m-%d")


def load_reports(reports_dir):
    """摄入：读投放目录下所有 report json。坏 JSON 单条跳过，不炸全流程。"""
    reports, bad_files = [], []
    for p in sorted(Path(reports_dir).glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            data.setdefault("_source_path", str(p))
            if data.get("source") is None:
                data["source"] = "synthetic_demo" if "_synth" in p.stem or p.stem.startswith(("T-", "d2m")) else "analysis_agent"
            reports.append(data)
        except Exception as e:  # noqa: BLE001
            bad_files.append({"file": p.name, "error": str(e)[:120]})
    return reports, bad_files


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rsi_v2")
    ap.add_argument("--reports-dir", default=str(HERE / "data" / "reports"))
    ap.add_argument("--out", default=str(HERE / "out"))
    ap.add_argument("--manifest", default=str(HERE / "data" / "manifest.jsonl"))
    ap.add_argument("--feedback", default=str(HERE / "data" / "feedback.jsonl"))
    ap.add_argument("--ledger", default=None)
    ap.add_argument("--strict", action="store_true", help="任一步骤失败退出码 1")
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    ledger_path = Path(args.ledger or (out / "ledger.jsonl"))
    step_status = {}
    summary = {"run_ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "steps": step_status}

    def step(name, fn):
        print(f"\n{'=' * 64}\nStep · {name}\n{'=' * 64}")
        try:
            result = fn()
            step_status[name] = "ok"
            return result
        except Exception as e:  # noqa: BLE001
            step_status[name] = f"FAILED: {e}"
            print(f"  !! 步骤失败（流程继续）: {e}")
            return None

    # ① 摄入 + ② 强校验（单条隔离）
    reports, bad_files = load_reports(args.reports_dir)
    valid, rejected = [], []
    for r in reports:
        errs = validate_report_v2(r)
        if errs:
            rejected.append({"trace_id": r.get("trace_id", "?"), "errors": errs})
        else:
            valid.append(r)
    step_status["ingest"] = f"ok: {len(valid)} valid / {len(rejected)} rejected / {len(bad_files)} unreadable"
    print(f"[ingest] 有效 {len(valid)} · 校验拒收 {len(rejected)} · 无法解析 {len(bad_files)}")
    for rj in rejected:
        print(f"  - 拒收 {rj['trace_id']}: {'; '.join(rj['errors'][:3])}")
    summary["reports_valid"], summary["reports_rejected"] = len(valid), rejected
    summary["files_unreadable"] = bad_files
    # 全量拒收/无法解析（投喂了数据但一条都没通过）在 strict 下应视为失败，
    # 避免上游 schema 变更导致经验库静默停更而 CI 仍报成功。
    if not valid and (rejected or bad_files):
        step_status["ingest"] = f"FAILED: {len(valid)} valid / {len(rejected)} rejected / {len(bad_files)} unreadable"

    # ③ 台账（幂等追加 + 复发追踪）
    manifest = read_jsonl(args.manifest)
    feedback_rows = read_jsonl(args.feedback)
    feedback = {f.get("trace_id"): f for f in feedback_rows}
    manifest_by_trace = {r.get("trace_id"): r for r in manifest}

    def do_ledger():
        recs = []
        for r in valid:
            rec = to_record(
                r, manifest_by_trace.get(r.get("trace_id")), feedback.get(r.get("trace_id")),
                report_path=r.get("_source_path", ""),
            )
            errs = validate_ledger_record(rec)
            if errs:
                print(f"  - 台账记录校验失败 {rec.get('record_id')}: {errs[:2]}")
                continue
            recs.append(rec)
        led = Ledger(ledger_path)
        n_before = len(led.rows)
        led.merge(recs)
        rows = led.save()
        print(f"[ledger] 追加 {len(recs)} 条（已有 {n_before}）→ 共 {len(rows)} 行，幂等")
        return led, rows
    led_result = step("ledger", do_ledger) or (Ledger(ledger_path), [])
    ledger, rows = led_result
    recurrence = ledger.recurrence()
    stats = ledger.stats()
    summary["ledger"] = stats

    # ④ 进化层
    passes = [r for r in manifest if r.get("outcome") == "pass"]
    evo = step("evolve", lambda: run_evolution(valid, passes, out))
    if evo is None:
        cards, rejected_cards, clusters, stored = [], [], [], []
    else:
        cards, rejected_cards, clusters, stored, store = evo
    print(f"[evolve] 候选卡 {len(cards)} · 拒收 {len(rejected_cards)} · 聚类 {len(clusters)} 组")
    summary["evolution"] = {"candidates": len(cards), "rejected": rejected_cards,
                            "clusters": [{"signature": c["signature"], "support": c["support_count"],
                                          "status": c["status"], "card_id": c["card"]["id"]} for c in clusters]}

    # ⑤ 生命周期治理
    actions = step("lifecycle", lambda: apply_lifecycle(stored, store, today=TODAY)) or []
    print(f"[lifecycle] 治理动作 {len(actions)} 项")
    summary["lifecycle_actions"] = actions

    # ⑥ 门禁
    conflicts = step("conflicts", lambda: find_conflicts(stored)) or []
    gate_results = [decide(c["card"], recurrence, ledger.badcase_traces(), conflicts,
                          today=TODAY) for c in clusters]
    for g in gate_results:
        print(f"[gate] {g['card_id']}: {g['decision']}" + (f" ({'; '.join(g['reasons'])})" if g["reasons"] else ""))
    summary["gate"] = gate_results
    summary["conflicts"] = conflicts

    # ⑦ 注入演示（真实 prompt 块）
    # 演示 query 从聚类结果自动派生（每个 active/candidate 签名取一条触发场景），
    # 而非硬编码死数据——这样换数据集/接真实数据后检索演示仍能验证到位。
    all_cards = store.load_all() if evo else []
    queries = []
    seen = set()
    for c in clusters:
        card = c["card"]
        domain, skill = card.get("domain"), card.get("skill")
        if not domain or (domain, skill) in seen:
            continue
        seen.add((domain, skill))
        qtype = (card.get("trigger") or {}).get("query_type") or ""
        queries.append((domain, skill, f"帮我处理一个{qtype}任务（{domain}/{skill}）"))
    if not queries:  # 无聚类时退回默认演示
        queries = [("music", "recommend", "推荐些王力宏的歌")]
    retrievals = []
    for domain, skill, query in queries:
        block, hits = render_injection(all_cards, domain, skill, query, top_k=3)
        retrievals.append({"domain": domain, "skill": skill, "query": query,
                           "hits": [{"score": s, "id": c["id"]} for s, c in hits],
                           "prompt_block": block})
        print(f"[inject] {domain}/{skill}「{query}」→ {len(hits)} 条命中")
    summary["retrievals"] = retrievals

    # ⑧ 周报 + summary
    produced_by = [r.get("produced_by", {}).get("provider", "unknown") for r in valid]
    md = weekly.render(rows, stats, recurrence, clusters, gate_results, conflicts,
                       actions, store.stats() if evo else {}, retrievals, produced_by,
                       {"ts": summary["run_ts"], "reports_dir": args.reports_dir,
                        "step_status": step_status,
                        "synthetic_count": sum(1 for r in rows if r.get("source") == "synthetic_demo")})
    (out / "weekly_report.md").write_text(md, encoding="utf-8")
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    failed = [k for k, v in step_status.items() if str(v).startswith("FAILED")]
    print(f"\n完成：周报 {out / 'weekly_report.md'} · summary {out / 'summary.json'} · 台账 {ledger_path}")
    print(f"步骤状态：{step_status}")
    return 1 if (args.strict and failed) else 0


if __name__ == "__main__":
    sys.exit(main())
