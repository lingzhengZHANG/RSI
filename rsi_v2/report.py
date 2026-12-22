"""周报与健康看板：台账统计、签名复发趋势、聚类与门禁队列、库健康度、注入演示。"""

from collections import Counter


def render(ledger_rows, ledger_stats, recurrence, clusters, gate_results, conflicts,
           lifecycle_actions, store_stats, retrievals, produced_by, run_meta):
    L = []
    L.append("# RSI 自进化周报（rsi_v2）")
    L.append("")
    L.append(f"- 运行：{run_meta.get('ts', '')} · 输入目录 `{run_meta.get('reports_dir', '')}`")
    L.append(f"- 台账：{ledger_stats['total']} 行（复发签名 {len(recurrence)} 个）")
    L.append(f"- 严重度分布：{ledger_stats['by_severity']}")
    L.append(f"- 经验库：{store_stats}")
    prod = dict(Counter(produced_by))
    L.append(f"- report 产出方：{prod}")
    L.append("")

    L.append("## 1. 签名复发趋势（跨天出现的签名 = 优先修）")
    L.append("")
    L.append("| 签名 | 台账行数 | 出现日期 | 涉及 trace |")
    L.append("|---|---|---|---|")
    for sig, d in sorted(recurrence.items(), key=lambda kv: (-len(kv[1]["dates"]), -kv[1]["count"])):
        L.append(f"| `{sig}` | {d['count']} | {'、'.join(d['dates']) or '-'} | {', '.join(d['traces'][:6])} |")
    L.append("")

    L.append("## 2. 失败签名聚类与门禁队列")
    L.append("")
    L.append("| 签名 | 复现 | 状态 | 反例 | 门禁决策 | 说明 |")
    L.append("|---|---|---|---|---|---|")
    gate_by_id = {g["card_id"]: g for g in gate_results}
    for c in clusters:
        card = c["card"]
        g = gate_by_id.get(card["id"], {"decision": "-", "reasons": []})
        why = "; ".join(g.get("reasons", []))[:80]
        L.append(f"| `{c['signature']}` | {c['support_count']} | **{c['status']}** | "
                 f"{len(c.get('counterexamples', []))} | **{g['decision']}** | {why} |")
    L.append("")

    blocked = [g for g in gate_results if g["decision"] == "BLOCKED"]
    human = [g for g in gate_results if g["decision"] == "NEEDS_HUMAN"]
    L.append("## 3. 待人工事项")
    L.append("")
    L.append(f"- 门禁 NEEDS_HUMAN：{len(human)} 条；BLOCKED：{len(blocked)} 条；运行期冲突：{len(conflicts)} 组")
    for g in human:
        L.append(f"  - `{g['card_id']}`：{'；'.join(g['reasons'])}")
    for g in blocked:
        L.append(f"  - `{g['card_id']}`（**BLOCKED**）：{'；'.join(g['reasons'])}")
    for c in conflicts:
        L.append(f"  - 冲突组 `{c['key']}`：{', '.join(c['cards'])} → {', '.join(c['patch_files'])}")
    for a in lifecycle_actions:
        L.append(f"  - 治理动作：`{a['card']}` {a['action']} — {a['detail']}")
    L.append("")

    L.append("## 4. 经验卡明细（active 及以上）")
    L.append("")
    for c in clusters:
        card = c["card"]
        if card.get("status") not in ("active", "verified"):
            continue
        trig = card.get("trigger", {})
        L.append(f"### `{card['id']}` · {card['status']}")
        L.append("")
        L.append(f"- 签名：`{card.get('signature', '')}`")
        L.append(f"- 症状：{card.get('symptom', '')}")
        L.append(f"- 根因：{card.get('root_cause', '')}")
        L.append(f"- 触发：query_type=「{trig.get('query_type', '')}」且 {trig.get('condition', '')}；排除：{'、'.join(trig.get('exclude', [])) or '无'}")
        L.append(f"- 反例（回归检查通过）：{', '.join(card.get('counterexamples', [])) or '无'}")
        L.append(f"- 可证伪预测：{card.get('falsifiable_prediction', '')}")
        ev = "; ".join(f"{e.get('trace_id')} @ {e.get('anchor')}" for e in card.get("evidence", []))
        L.append(f"- 证据：{ev}")
        L.append("")

    L.append("## 5. 检索注入演示（真实可拼接的 prompt 块）")
    L.append("")
    for r in retrievals:
        L.append(f"**{r['domain']} / {r['skill']}** — 「{r['query']}」 → 命中 {len(r['hits'])} 条")
        L.append("")
        L.append("```text")
        L.append(r["prompt_block"])
        L.append("```")
        L.append("")

    L.append("## 6. 运行健康度")
    L.append("")
    L.append(f"- 各步骤状态：{run_meta.get('step_status', {})}")
    L.append(f"- 历史台账中的合成演示数据：{run_meta.get('synthetic_count', 0)} 行（生产运行时应为 0）")
    L.append("")
    return "\n".join(L) + "\n"
