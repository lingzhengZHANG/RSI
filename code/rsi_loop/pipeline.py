"""RSI 打通一键流水线：doctor → generate(理想 report) → validate → 台账 → 经验卡 → 周报。

用法：
    python3 pipeline.py            # 全流程
    python3 pipeline.py doctor     # 只看 provider 状态与折扣排序
    python3 pipeline.py generate   # 只生成理想 report
"""

import json
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT4TEST = HERE.parent
SCAFFOLD = PROJECT4TEST / "scaffold"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SCAFFOLD))

from local_synth import build_tasks  # noqa: E402
from validate import validate_report_v2, validate_ledger_record  # noqa: E402
from bridge import build_ledger, write_ledger, read_manifest, read_feedback  # noqa: E402
import swarm  # noqa: E402

from evolution.extract import extract_all  # noqa: E402
from evolution.cluster import cluster_candidates  # noqa: E402
from evolution.store import ExperienceStore  # noqa: E402
from evolution.retrieve import retrieve, format_injection  # noqa: E402
from evolution.adapters import write_jsonl  # noqa: E402

OUT = HERE / "out"
REPORTS_DIR = HERE / "ideal_reports"
LOG_PATH = HERE / "run_logs" / "dispatch.jsonl"
MANIFEST = HERE / "dataset" / "manifest.jsonl"
FEEDBACK = HERE / "dataset" / "feedback.jsonl"


def step_validate():
    reports, rejected = [], []
    order = [row["trace_id"] for row in read_manifest(MANIFEST)]
    files = sorted(REPORTS_DIR.glob("*.json"), key=lambda p: (order.index(p.stem) if p.stem in order else 999, p.name))
    for p in files:
        data = json.loads(p.read_text(encoding="utf-8"))
        errs = validate_report_v2(data)
        if errs:
            rejected.append({"trace_id": data.get("trace_id", p.stem), "errors": errs})
        else:
            data["_source_path"] = str(p)
            reports.append(data)
    print(f"[validate] report v2 通过 {len(reports)} 份，拒收 {len(rejected)} 份")
    return reports, rejected


def step_ledger(reports):
    manifest = read_manifest(MANIFEST)
    feedback = read_feedback(FEEDBACK)
    paths = {r["trace_id"]: r.pop("_source_path", "") for r in reports}
    rows = build_ledger(reports, manifest, feedback, report_paths=paths)
    bad_ledger = []
    for r in rows:
        errs = validate_ledger_record(r)
        if errs:
            bad_ledger.append({"record_id": r.get("record_id"), "errors": errs})
    write_ledger(rows, OUT / "ledger.jsonl")
    print(f"[ledger] 台账写入 {len(rows)} 行（幂等），字段校验失败 {len(bad_ledger)} 行")
    return rows, manifest, bad_ledger


def step_evolution(reports, manifest, rejected_reports):
    cards, rejected = extract_all(reports, ttl_days=90)
    write_jsonl(OUT / "candidates.jsonl", cards)
    write_jsonl(OUT / "rejected.jsonl", rejected)
    print(f"[extract] 候选经验卡 {len(cards)} 张，拒收 {len(rejected)} 条")

    passes = [r for r in manifest if r.get("outcome") == "pass"]
    clusters = cluster_candidates(cards, passes, min_support=2, min_counterexamples=2)
    (OUT / "clusters.json").write_text(json.dumps(clusters, ensure_ascii=False, indent=2), encoding="utf-8")
    # 每次全量重跑前清空经验库，避免旧产物影响本次结果（幂等重算）
    shutil.rmtree(OUT / "experiences", ignore_errors=True)
    store = ExperienceStore(OUT)
    stored = []
    for c in clusters:
        stored.append(store.upsert(c["card"]))
    stats = store.stats()
    active = sum(1 for c in clusters if c["status"] == "active")
    print(f"[cluster] 聚类 {len(clusters)} 组（active {active} / candidate {len(clusters)-active}），经验库 {stats}")

    # 检索演示：理想情况下应该命中对应 active 经验卡
    queries = [
        ("music", "playlist_edit", "帮我把这个歌单续写 30 分钟，风格保持轻快"),
        ("music", "recommend", "推荐些王力宏的歌"),
        ("browser", "web_navigate", "帮我打开设置页面并点击确认按钮"),
    ]
    all_cards = store.load_all()
    retrievals = []
    for domain, skill, query in queries:
        res = retrieve(all_cards, domain, skill, query, top_k=3)
        retrievals.append({
            "domain": domain, "skill": skill, "query": query,
            "hits": [{"score": s, "id": c["id"], "injection": format_injection(c)} for s, c in res],
        })
        print(f"[retrieve] {domain}/{skill} 「{query}」 → {len(res)} 条命中")
        for s, c in res:
            print(f"    [{s}] {c['id']} {format_injection(c)}")
    return cards, rejected, clusters, stored, stats, retrievals


def render_weekly(ledger, clusters, stored, stats, rejected, retrievals, rejected_reports, log_rows):
    L = []
    L.append("# RSI 自进化周报（rsi_loop 实跑产物）")
    L.append("")
    L.append(f"- 台账记录：{len(ledger)} 条（S1 {sum(1 for r in ledger if r['severity']=='S1')} / S2 {sum(1 for r in ledger if r['severity']=='S2')} / S3 {sum(1 for r in ledger if r['severity']=='S3')}）")
    L.append(f"- 经验卡总数：{stats.get('total', 0)}；状态分布：{stats.get('by_status', {})}")
    prod = Counter(r["provider"] for r in log_rows)
    L.append(f"- 本轮 report 产出方：{dict(prod)}")
    L.append(f"- 校验拒收：report {len(rejected_reports)} 份 / 提取拒收 {len(rejected)} 条")
    L.append("")
    L.append("## 1. 失败签名聚类（Top clusters）")
    L.append("")
    L.append("| 签名 | 复现次数 | 状态 | 反例数 | 反例 trace | 补丁目标 |")
    L.append("|---|---|---|---|---|---|")
    for c in clusters:
        card = c["card"]
        pt = card.get("patch_target") or {}
        tgt = f"{pt.get('file','')} § {pt.get('section','')}"
        L.append(f"| `{c['signature']}` | {c['support_count']} | **{c['status']}** | {len(c.get('counterexamples', []))} | {', '.join(c.get('counterexamples', []))} | {tgt} |")
    L.append("")
    L.append("## 2. 经验卡明细")
    L.append("")
    for c in stored:
        trig = c.get("trigger", {})
        L.append(f"### `{c['id']}` · {c['status']}")
        L.append("")
        L.append(f"- 签名：`{c.get('signature','')}`")
        L.append(f"- 症状：{c.get('symptom','')}")
        L.append(f"- 根因：{c.get('root_cause','')}")
        L.append(f"- 触发条件：query_type=「{trig.get('query_type','')}」且 {trig.get('condition','')}；排除：{'、'.join(trig.get('exclude', [])) or '无'}")
        L.append(f"- 反例：{', '.join(c.get('counterexamples', [])) or '无'}")
        L.append(f"- 可证伪预测：{c.get('falsifiable_prediction','')}")
        L.append(f"- 证据：{'; '.join(e.get('trace_id','') + ' @ ' + e.get('anchor','') for e in c.get('evidence', []))}")
        if c.get("notes"):
            L.append(f"- 备注：{c['notes']}")
        L.append("")
    L.append("## 3. 检索注入演示")
    L.append("")
    for r in retrievals:
        L.append(f"**{r['domain']} / {r['skill']}** — 「{r['query']}」")
        L.append("")
        if not r["hits"]:
            L.append("- （无命中）")
        for h in r["hits"]:
            L.append(f"- `[{h['score']}]` `{h['id']}`：{h['injection']}")
        L.append("")
    if rejected:
        L.append("## 4. 提取拒收")
        L.append("")
        for r in rejected:
            L.append(f"- `{r.get('trace_id')}`：{r.get('reason')}")
        L.append("")
    return "\n".join(L) + "\n"


def main(argv=None):
    argv = argv or sys.argv[1:]
    cfg = swarm.load_config()
    if argv and argv[0] == "doctor":
        swarm.print_doctor(swarm.probe_all(cfg))
        return 0

    print("=" * 72)
    print("Step 0 · provider 探测（折扣力度排序）")
    print("=" * 72)
    probes = swarm.probe_all(cfg)
    swarm.print_doctor(probes)

    if not (argv and argv[0] == "validate-only"):
        print("\n" + "=" * 72)
        print("Step 1 · swarm 并行生成理想 report v2")
        print("=" * 72)
        swarm.generate_all(cfg, REPORTS_DIR, LOG_PATH)
    log_rows = [json.loads(l) for l in LOG_PATH.read_text(encoding="utf-8").splitlines() if l.strip()] if LOG_PATH.exists() else []

    print("\n" + "=" * 72)
    print("Step 2 · 校验 report v2")
    print("=" * 72)
    reports, rejected_reports = step_validate()

    print("\n" + "=" * 72)
    print("Step 3 · 桥接层写台账（P0）")
    print("=" * 72)
    ledger, manifest, bad_ledger = step_ledger(reports)

    print("\n" + "=" * 72)
    print("Step 4 · 经验层：提取 → 聚类 → 反例 → 三层库 → 检索（P1）")
    print("=" * 72)
    cards, rejected, clusters, stored, stats, retrievals = step_evolution(reports, manifest, rejected_reports)

    weekly = render_weekly(ledger, clusters, stored, stats, rejected, retrievals, rejected_reports, log_rows)
    (OUT / "weekly_report.md").write_text(weekly, encoding="utf-8")
    summary = {
        "providers": [{"name": p["name"], "installed": p["installed"], "auth": p["auth"],
                       "runnable": p["runnable"], "discount_depth": p["metrics"]["discount_depth"],
                       "unit_cost": p["metrics"]["unit_cost"], "detail": p["detail"]} for p in probes],
        "tasks": len(build_tasks()),
        "reports_valid": len(reports),
        "reports_rejected": rejected_reports,
        "ledger_rows": len(ledger),
        "ledger_invalid": bad_ledger,
        "candidates": len(cards),
        "extract_rejected": rejected,
        "clusters": [{"signature": c["signature"], "support": c["support_count"], "status": c["status"],
                      "counterexamples": len(c["counterexamples"]), "card_id": c["card"]["id"]} for c in clusters],
        "experience_stats": stats,
        "retrievals": retrievals,
        "produced_by": dict(Counter(r["provider"] for r in log_rows)),
    }
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n" + "=" * 72)
    print(f"完成：周报 {OUT / 'weekly_report.md'} · 台账 {OUT / 'ledger.jsonl'} · 摘要 {OUT / 'summary.json'}")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    sys.exit(main())