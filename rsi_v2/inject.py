"""经验注入：global 铁律层 + skill 检索层，输出可直接拼进业务 prompt 的文本块。

v1（rsi_loop）的检索演示只 print 出来；v2 交付的是真正可用的注入物：
render_injection() 返回 (prompt_block, hits)，prompt_block 直接拼进
对应 skill 的提示词即可。复用 scaffold/evolution 的打分逻辑。
"""

import sys
from pathlib import Path

SCAFFOLD = Path(__file__).resolve().parent.parent / "scaffold"
sys.path.insert(0, str(SCAFFOLD))

from evolution.retrieve import retrieve, score_card  # noqa: E402


def _card_line(card):
    trig = card.get("trigger") or {}
    pt = card.get("patch_target") or {}
    pred = card.get("falsifiable_prediction", "")
    lines = [
        f"- [{card['status']}] {card['id']}（复现 {card.get('support_count', 1)} 次 / 反例 {len(card.get('counterexamples', []))} 条）",
        f"  适用：{trig.get('query_type', '')} 且 {trig.get('condition', '')}；排除：{'、'.join(trig.get('exclude', [])) or '无'}",
        f"  教训：{card.get('root_cause', '')}",
    ]
    if pt.get("file"):
        lines.append(f"  关联补丁：{pt.get('type', 'prompt')} {pt.get('file')} § {pt.get('section', '')}")
    if pred:
        lines.append(f"  预期效果：{pred}")
    return "\n".join(lines)


def render_injection(all_cards, domain, skill, query, top_k=3):
    """返回 (prompt_block, hits)。hits = [(score, card)]，prompt_block 可直接拼接。"""
    hits = retrieve(all_cards, domain, skill, query, top_k=top_k)
    globals_ = [c for c in all_cards if c.get("scope") == "global"
                and c.get("status") in ("active", "verified")]
    parts = []
    if globals_:
        parts.append("【铁律（所有请求生效）】")
        parts.extend(_card_line(c) for c in globals_[:5])
    if hits:
        parts.append(f"【{skill} 技能经验（由失败案例沉淀，命中当前场景时必须遵守）】")
        for s, c in hits:
            parts.append(f"（相关度 {s}）")
            parts.append(_card_line(c))
    block = "\n".join(parts) if parts else "（本场景暂无沉淀经验）"
    return block, hits
