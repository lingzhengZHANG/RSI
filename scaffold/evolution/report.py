"""生成 Markdown 周报/摘要。"""


def render_report(cards, clusters, stats, rejected=None):
    lines = ["# 经验积累周报（骨架示例）", ""]
    lines.append(f"- 经验卡总数：{stats.get('total', 0)}")
    for status, count in sorted(stats.get("by_status", {}).items()):
        lines.append(f"- 状态 `{status}`：{count}")
    lines.append("")

    lines.append("## Top clusters")
    lines.append("")
    lines.append("| 签名 | 复现次数 | 状态 | 反例数 |")
    lines.append("|---|---|---|---|")
    for c in clusters[:10]:
        lines.append(
            f"| `{c['signature']}` | {c['support_count']} | {c['status']} | "
            f"{len(c.get('counterexamples', []))} |"
        )
    lines.append("")

    review = [c for c in cards if c.get("status") == "candidate"]
    if review:
        lines.append("## 待人工审核（candidate）")
        lines.append("")
        for c in review:
            lines.append(
                f"- `{c['id']}` {c.get('symptom', '')}（{c.get('signature', '')}）"
            )
        lines.append("")

    if rejected:
        lines.append("## 拒收报告")
        lines.append("")
        for r in rejected:
            lines.append(f"- `{r.get('trace_id', '')}`：{r.get('reason', '')}")
        lines.append("")

    return "\n".join(lines)
