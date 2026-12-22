"""命令行入口：demo / extract / cluster / retrieve / report。"""

import argparse
import json
import sys
from pathlib import Path

from .adapters import LocalManifestSource, read_feedback, write_jsonl
from .cluster import cluster_candidates
from .extract import extract_all
from .report import render_report
from .retrieve import format_injection, retrieve
from .store import ExperienceStore


def load_config(path):
    cfg_path = Path(path).resolve()
    with cfg_path.open("r", encoding="utf-8") as f:
        cfg = json.load(f)
    base = cfg_path.parent
    for key in ("reports_dir", "manifest_path", "feedback_path", "data_dir"):
        if key in cfg and not Path(cfg[key]).is_absolute():
            cfg[key] = str(base / cfg[key])
    return cfg


def run_extract(cfg):
    source = LocalManifestSource(cfg["manifest_path"], cfg["reports_dir"])
    reports = source.load_reports()
    cards, rejected = extract_all(reports, ttl_days=cfg.get("ttl_days", 90))
    data_dir = Path(cfg["data_dir"])
    write_jsonl(data_dir / "candidates.jsonl", cards)
    write_jsonl(data_dir / "rejected.jsonl", rejected)
    return cards, rejected


def run_cluster(cfg, cards=None):
    if cards is None:
        cards_path = Path(cfg["data_dir"]) / "candidates.jsonl"
        cards = []
        if cards_path.exists():
            with cards_path.open("r", encoding="utf-8") as f:
                cards = [json.loads(line) for line in f if line.strip()]
    source = LocalManifestSource(cfg["manifest_path"], cfg["reports_dir"])
    clusters = cluster_candidates(
        cards,
        source.list_passes(),
        min_support=cfg.get("min_support", 2),
        min_counterexamples=cfg.get("min_counterexamples", 2),
    )
    data_dir = Path(cfg["data_dir"])
    data_dir.mkdir(parents=True, exist_ok=True)
    with (data_dir / "clusters.json").open("w", encoding="utf-8") as f:
        json.dump(clusters, f, ensure_ascii=False, indent=2)
    store = ExperienceStore(cfg["data_dir"])
    for c in clusters:
        store.upsert(c["card"])
    return clusters, store


def run_retrieve(cfg, domain, skill, query, top_k=None):
    store = ExperienceStore(cfg["data_dir"])
    cards = store.load_all()
    k = top_k or cfg.get("top_k", 3)
    results = retrieve(cards, domain, skill, query, top_k=k)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(prog="evolution")
    sub = parser.add_subparsers(dest="command", required=True)

    p_demo = sub.add_parser("demo", help="用样例数据跑通全流程")
    p_demo.add_argument("--config", default="config.example.json")

    for name in ("extract", "cluster", "report"):
        p = sub.add_parser(name)
        p.add_argument("--config", default="config.example.json")

    p_ret = sub.add_parser("retrieve")
    p_ret.add_argument("--config", default="config.example.json")
    p_ret.add_argument("--domain", required=True)
    p_ret.add_argument("--skill", required=True)
    p_ret.add_argument("--query", required=True)
    p_ret.add_argument("--top-k", type=int, default=None)

    args = parser.parse_args(argv)
    cfg = load_config(args.config)

    if args.command == "demo":
        cards, rejected = run_extract(cfg)
        print(f"提取候选经验卡 {len(cards)} 张，拒收 {len(rejected)} 条")
        clusters, store = run_cluster(cfg, cards)
        print(f"聚类 {len(clusters)} 组")
        for c in clusters:
            print(
                f"  - {c['signature']}  support={c['support_count']} "
                f"status={c['status']} counterexamples={len(c['counterexamples'])}"
            )
        results = run_retrieve(
            cfg,
            "music",
            "playlist_edit",
            "帮我把这个歌单续写 30 分钟，风格保持轻快",
        )
        print("检索示例（music / playlist_edit）：")
        for score, card in results:
            print(f"  [{score}] {card['id']} {format_injection(card)}")
        stats = store.stats()
        text = render_report(store.load_all(), clusters, stats, rejected)
        report_path = Path(cfg["data_dir"]) / "report.md"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(text, encoding="utf-8")
        print(f"周报已写入 {report_path}")
        return 0

    if args.command == "extract":
        cards, rejected = run_extract(cfg)
        print(f"提取候选经验卡 {len(cards)} 张，拒收 {len(rejected)} 条")
        return 0

    if args.command == "cluster":
        clusters, store = run_cluster(cfg)
        print(f"聚类 {len(clusters)} 组，经验库 {store.stats()}")
        return 0

    if args.command == "retrieve":
        results = run_retrieve(cfg, args.domain, args.skill, args.query, args.top_k)
        if not results:
            print("未检索到可用经验")
            return 0
        for score, card in results:
            print(f"[{score}] {card['id']}  {format_injection(card)}")
        return 0

    if args.command == "report":
        store = ExperienceStore(cfg["data_dir"])
        cards = store.load_all()
        clusters_path = Path(cfg["data_dir"]) / "clusters.json"
        clusters = []
        if clusters_path.exists():
            with clusters_path.open("r", encoding="utf-8") as f:
                clusters = json.load(f)
        text = render_report(cards, clusters, store.stats())
        print(text)
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
