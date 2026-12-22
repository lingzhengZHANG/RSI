"""经验库：按 skill / domain / global 三层落盘，按签名幂等合并。"""

import json
from pathlib import Path


class ExperienceStore:
    def __init__(self, data_dir):
        self.root = Path(data_dir) / "experiences"
        for scope in ("skill", "domain", "global"):
            (self.root / scope).mkdir(parents=True, exist_ok=True)

    def load_all(self):
        cards = []
        for scope in ("skill", "domain", "global"):
            for p in sorted((self.root / scope).glob("*.json")):
                with p.open("r", encoding="utf-8") as f:
                    cards.append(json.load(f))
        return cards

    def upsert(self, card):
        existing = None
        for c in self.load_all():
            if c.get("signature") == card.get("signature"):
                existing = c
                break
        if existing:
            merged = dict(existing)
            merged["support_count"] = max(
                int(existing.get("support_count", 1)),
                int(card.get("support_count", 1)),
            )
            merged["evidence"] = _union_by(
                existing.get("evidence", []),
                card.get("evidence", []),
                key=lambda e: (e.get("trace_id"), e.get("anchor")),
            )
            merged["counterexamples"] = sorted(
                set(existing.get("counterexamples", []))
                | set(card.get("counterexamples", []))
            )
            merged["status"] = card.get("status", existing.get("status"))
            merged["notes"] = sorted(
                set(existing.get("notes", [])) | set(card.get("notes", []))
            )
            card = merged
        scope = card.get("scope", "skill")
        path = self.root / scope / f"{card['id']}.json"
        with path.open("w", encoding="utf-8") as f:
            json.dump(card, f, ensure_ascii=False, indent=2)
        return card

    def stats(self):
        cards = self.load_all()
        by_status = {}
        for c in cards:
            by_status[c.get("status", "unknown")] = (
                by_status.get(c.get("status", "unknown"), 0) + 1
            )
        return {"total": len(cards), "by_status": by_status}


def _union_by(left, right, key):
    seen, out = set(), []
    for item in list(left) + list(right):
        k = key(item)
        if k in seen:
            continue
        seen.add(k)
        out.append(item)
    return out
