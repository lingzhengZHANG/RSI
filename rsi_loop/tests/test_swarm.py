"""swarm / bridge 自测（不依赖网络、不消耗额度）。

运行：python3 -m unittest discover -s tests -v
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import swarm  # noqa: E402
import bridge  # noqa: E402
from validate import validate_report_v2  # noqa: E402

FAKE_CLI = r'''
import json, re, sys
mode = sys.argv[1] if len(sys.argv) > 1 else "ok"
if "--version" in sys.argv:
    print("fake-cli 1.0"); sys.exit(0)
prompt = sys.stdin.read()
if not prompt.strip():
    print("ready"); sys.exit(0)
tid = re.search(r'"trace_id":\s*"([^"]+)"', prompt).group(1)
if mode == "bad":
    print(json.dumps({"result": "抱歉，我没法输出 JSON"}))
    sys.exit(0)
report = {
    "schema_version": "report-v2", "trace_id": tid, "domain": "music", "skill": "playlist_edit",
    "query_type": "歌单续写", "created_at": "2026-12-15", "analyzed_at": "2026-12-15",
    "versions": {"agent": "v1.4.2", "rubric": "v2.1.0", "model": "model-x-2026-11"},
    "conclusion": "fail", "failed_stage": "plan",
    "stage_findings": {"web_knowledge": "pass", "session_context": "pass", "plan": "fail", "worker": "pass",
                        "final": "pass", "session_update": "pass", "card": "pass"},
    "stage_verdict": {"plan": "own_error"}, "root_cause_type": "missing_constraint_check",
    "symptom": "s", "root_cause": "rc",
    "evidence": [{"trace_id": tid, "anchor": "plan.step[1]", "quote": "q"}],
    "trigger": {"query_type": "歌单续写", "condition": "c", "exclude": []},
    "repair_hints": [{"stage": "plan", "target": {"type": "prompt", "file": "references/plan.md", "section": "s"}, "action": "a"}],
    "falsifiable_prediction": "p", "severity": "S2", "severity_source": "rubric",
}
print(json.dumps({"type": "result", "result": "```json\n" + json.dumps(report, ensure_ascii=False) + "\n```"}))
'''


class SwarmTest(unittest.TestCase):
    def _provider(self, tmp, name, mode, discount_price):
        script = tmp / f"{name}.py"
        script.write_text(FAKE_CLI, encoding="utf-8")
        cmd = [sys.executable, str(script), mode]
        return {
            "name": name, "label": name, "kind": "cli",
            "version_argv": cmd + ["--version"],
            "auth_argv": cmd,
            "auth_ok_regex": "ready|trace_id",
            "auth_needs_login_regex": "login",
            "run": {"argv": cmd, "stdin": "prompt", "output": "json_envelope", "model": "fake"},
            "pricing": {"plans": [
                {"name": "fake", "list_price": 100, "effective_price": discount_price, "credits": 1000, "scope": "test"}
            ]},
        }

    def test_extract_report_from_envelope_and_fence(self):
        raw = json.dumps({"result": "好的：\n```json\n{\"trace_id\":\"T-1\",\"failed_stage\":\"plan\",\"evidence\":[]}\n```"})
        rep = swarm.extract_report(swarm._envelope_text(json.loads(raw)))
        self.assertEqual(rep["trace_id"], "T-1")

    def test_discount_order(self):
        tmp = Path(tempfile.mkdtemp())
        cfg = {"providers": [self._provider(tmp, "cheap", "ok", 90), self._provider(tmp, "promo", "ok", 50)]}
        probes = swarm.probe_all(cfg)
        self.assertEqual([p["name"] for p in probes if p["runnable"]], ["promo", "cheap"])

    def test_dispatch_falls_through_bad_provider_to_good(self):
        tmp = Path(tempfile.mkdtemp())
        # promo 折扣最大但返回垃圾 → 应自动降级到 cheap（折扣第二）
        cfg = {"providers": [
            self._provider(tmp, "promo", "bad", 50),
            self._provider(tmp, "cheap", "ok", 90),
            {"name": "local", "kind": "builtin", "always_available": True},
        ], "selection": {"task_timeout_sec": 30}}
        # 只跑 1 个任务，避免生成全部 10 份；构造单任务
        orig = swarm.build_tasks
        swarm.build_tasks = lambda: [{
            "task_id": "T-1001", "trace_id": "T-1001", "domain": "music", "skill": "playlist_edit",
            "manifest_row": {"trace_id": "T-1001"}, "seed_report": {},
            "brief": {"trace_id": "T-1001", "domain": "music"},
        }]
        try:
            out = tmp / "out"
            results, rows, _ = swarm.generate_all(cfg, out, tmp / "log.jsonl", verbose=False)
        finally:
            swarm.build_tasks = orig
        self.assertEqual(rows[0]["provider"], "cheap")
        self.assertEqual([a["provider"] for a in rows[0]["attempts"]], ["promo", "cheap"])
        self.assertEqual(results["T-1001"]["produced_by"]["provider"], "cheap")

    def test_ledger_idempotent(self):
        rep = json.loads((HERE / "ideal_reports" / "T-1001.json").read_text(encoding="utf-8"))
        manifest = [{"trace_id": "T-1001"}]
        a = bridge.build_ledger([rep], manifest)
        b = bridge.build_ledger([rep, rep], manifest)
        self.assertEqual(len(a), 1)
        self.assertEqual([r["record_id"] for r in a], [r["record_id"] for r in b])
        self.assertEqual(a[0]["severity"], "S2")
        self.assertEqual(a[0]["cluster_id"], "music|playlist_edit|plan|missing_constraint_check")


if __name__ == "__main__":
    unittest.main()