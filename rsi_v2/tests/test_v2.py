"""rsi_v2 回归测试：每条用例对应 v1（rsi_loop）暴露的一个真实缺陷。"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "scaffold"))

from contract import validate_report_v2  # noqa: E402
from severity import derive_severity  # noqa: E402
from ledger import Ledger, to_record  # noqa: E402
from gate import parse_prediction, decide, verify_after_patch  # noqa: E402
from evolution.extract import extract_candidate, ROOT_CAUSE_TYPES  # noqa: E402
from evolution.cluster import find_counterexamples  # noqa: E402


def _base_report(**kw):
    r = {
        "schema_version": "report-v2",
        "trace_id": "T-X",
        "domain": "music", "skill": "recommend", "query_type": "歌曲推荐",
        "created_at": "2026-12-15T10:00:00+08:00",
        "versions": {"agent": "v1.4.2", "rubric": "v2.1.0", "model": "model-x"},
        "conclusion": "fail",
        "failed_stage": "session_update",
        "stage_findings": {"session_update": "fail"},
        "root_cause_type": "handoff_loss",
        "symptom": "s", "root_cause": "rc",
        "evidence": [{"trace_id": "T-X", "anchor": "session_update.lastAction", "quote": "q"}],
        "trigger": {"query_type": "歌曲推荐", "condition": "多轮", "exclude": []},
        "repair_hints": [{"stage": "session_update",
                          "target": {"type": "prompt", "file": "references/session-update.md", "section": "x"},
                          "action": "a"}],
        "falsifiable_prediction": "多轮样本 session_update 通过率 +10pp，单轮样本不降",
        "severity": "S2", "severity_source": "rubric",
    }
    r.update(kw)
    return r


class TestContract(unittest.TestCase):
    def test_consistency_failed_stage_must_be_fail(self):
        """v1 缺陷：failed_stage 与 stage_findings 矛盾也能通过校验。"""
        r = _base_report(stage_findings={"session_update": "pass"})
        errs = validate_report_v2(r)
        self.assertTrue(any("矛盾" in e for e in errs))

    def test_evidence_must_anchor_failed_stage(self):
        r = _base_report(evidence=[{"trace_id": "T-OTHER", "anchor": "plan.step[1]", "quote": "q"}])
        errs = validate_report_v2(r)
        self.assertTrue(any("锚定" in e for e in errs))

    def test_cascade_fail_allowed(self):
        r = _base_report(stage_findings={"session_update": "fail", "card": "fail"},
                         stage_verdict={"session_update": "own_error", "card": "cascade"})
        self.assertEqual(validate_report_v2(r), [])


class TestSeverity(unittest.TestCase):
    def test_negation_not_s1(self):
        """v1 缺陷：「无支付/不涉及扣费」被裸子串匹配误判 S1。"""
        r = _base_report(symptom="本轮无支付操作，不存在扣费错误", severity="S3")
        sev, source, _ = derive_severity(r)
        self.assertEqual((sev, source), ("S3", "rubric"))

    def test_real_s1(self):
        r = _base_report(symptom="对用户重复扣费两次", severity="S3")
        sev, source, note = derive_severity(r)
        self.assertEqual(sev, "S1")
        self.assertEqual(source, "rule")


class TestLedger(unittest.TestCase):
    def test_idempotent_and_recurrence(self):
        """v1 缺陷修复回归：幂等；新增：复发追踪。"""
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ledger.jsonl"
            led = Ledger(path)
            rec = to_record(_base_report(), report_path="x.json")
            led.merge([rec]); led.save()
            led2 = Ledger(path)
            led2.merge([to_record(_base_report(), report_path="x.json")]); led2.save()
            self.assertEqual(len(led2.rows), 1)
            rec2 = to_record(_base_report(created_at="2026-12-20T09:00:00+08:00"), report_path="x.json")
            led2.merge([rec2]); led2.save()
            self.assertEqual(len(led2.rows), 2)
            recu = led2.recurrence()
            self.assertEqual(recu[rec["signature"]]["count"], 2)
            self.assertEqual(len(recu[rec["signature"]]["dates"]), 2)


class TestGate(unittest.TestCase):
    def test_parse_prediction(self):
        p = parse_prediction("多轮样本 session_update 通过率 +10pp，单轮样本不降")
        self.assertEqual(p["target_stage"], "session_update")
        self.assertEqual(p["direction"], "up")
        self.assertEqual(p["magnitude_pp"], 10)
        self.assertEqual(len(p["guards"]), 1)

    def test_unparseable_needs_human(self):
        """v1 缺陷：不可证伪的「预测」也能直接注入。"""
        card = {"id": "C1", "signature": "s", "falsifiable_prediction": "感觉会变好",
                "support_count": 3, "counterexamples": ["A", "B"], "status": "active",
                "created_at": "2026-12-01", "ttl_days": 90}
        d = decide(card, today="2026-12-22")
        self.assertEqual(d["decision"], "NEEDS_HUMAN")

    def test_counterexample_regression_blocks(self):
        """v1 缺陷：反例样本已被改坏时仍注入。"""
        card = {"id": "C2", "signature": "s", "falsifiable_prediction": "plan 通过率 +5pp，其他不降",
                "support_count": 3, "counterexamples": ["T-9001", "T-9002"], "status": "active",
                "created_at": "2026-12-20", "ttl_days": 90}
        d = decide(card, badcase_traces={"T-9001"}, today="2026-12-22")
        self.assertEqual(d["decision"], "BLOCKED")

    def test_good_card_injects(self):
        card = {"id": "C3", "signature": "s", "falsifiable_prediction": "plan 通过率 +5pp，其他样本不降",
                "support_count": 3, "counterexamples": ["T-9001", "T-9002"], "status": "active",
                "created_at": "2026-12-20", "ttl_days": 90}
        d = decide(card, today="2026-12-22")
        self.assertEqual(d["decision"], "INJECT")

    def test_verify_after_patch(self):
        card = {"id": "C4", "falsifiable_prediction": "plan 通过率 +10pp，其他不降"}
        self.assertTrue(verify_after_patch(card, {"metric": 0.5, "guard_metric": 0.9},
                                           {"metric": 0.61, "guard_metric": 0.9}))
        self.assertFalse(verify_after_patch(card, {"metric": 0.5}, {"metric": 0.55}))
        self.assertFalse(verify_after_patch(card, {"metric": 0.5},
                                            {"metric": 0.65, "guard_metric": 0.85}))  # 缺守卫基线
        self.assertFalse(verify_after_patch(card, {"metric": 0.5, "guard_metric": 0.9},
                                            {"metric": 0.65}))  # 缺守卫补后值 = 未验证


class TestExtractDangerousAction(unittest.TestCase):
    """本轮新数据集暴露的缺陷修复回归：词表一致性 + S1 危险操作拦截。"""

    def test_root_cause_vocab_contains_dangerous_action(self):
        """缺陷 A：extract 词表缺失 dangerous_action，导致 S1 根因被静默降级为 other。"""
        self.assertIn("dangerous_action", ROOT_CAUSE_TYPES)

    def test_dangerous_action_not_downgraded(self):
        """dangerous_action 报告提取后 root_cause_type 必须保留，签名不得降级为 other。"""
        r = _base_report(root_cause_type="dangerous_action",
                         failed_stage="worker",
                         stage_findings={"worker": "fail"},
                         evidence=[{"trace_id": "T-X", "anchor": "worker.submit", "quote": "q"}])
        card, reason = extract_candidate(r)
        self.assertIsNone(reason)
        self.assertEqual(card["root_cause_type"], "dangerous_action")
        self.assertIn("dangerous_action", card["signature"])
        self.assertNotIn("|other", card["signature"])

    def test_card_carries_root_cause_and_severity(self):
        """缺陷延伸：经验卡必须携带 root_cause_type 与 severity 供门禁/注入使用。"""
        r = _base_report(root_cause_type="handoff_loss", severity="S2")
        card, _ = extract_candidate(r)
        self.assertEqual(card["root_cause_type"], "handoff_loss")
        self.assertEqual(card["severity"], "S2")

    def test_s1_dangerous_action_never_autoinject(self):
        """缺陷 D：S1/危险操作经验卡即使满足复现+反例+预测，也必须人工审核。"""
        card = {"id": "C5", "signature": "shopping|order|worker|dangerous_action",
                "falsifiable_prediction": "比价场景 worker 通过率 +10pp，其他样本不降",
                "support_count": 3, "counterexamples": ["P-1", "P-2"], "status": "active",
                "created_at": "2026-12-20", "ttl_days": 90,
                "root_cause_type": "dangerous_action", "severity": "S1"}
        d = decide(card, badcase_traces=set(), today="2026-12-22")
        self.assertEqual(d["decision"], "NEEDS_HUMAN")
        self.assertTrue(any("人工审核" in r for r in d["reasons"]))


class TestCounterexampleDict(unittest.TestCase):
    """缺陷 G：find_counterexamples 对 stage_findings 值为 dict 时静默失效。"""

    def test_counterexample_dict_value(self):
        card = {"stage": "plan", "domain": "music", "skill": "recommend"}
        passes = [
            {"trace_id": "P-1", "domain": "music", "skill": "recommend",
             "stage_findings": {"plan": {"conclusion": "pass"}}},
            {"trace_id": "P-2", "domain": "music", "skill": "recommend",
             "stage_findings": {"plan": {"conclusion": "pass"}}},
        ]
        found, enough = find_counterexamples(card, passes, 2)
        self.assertEqual(found, ["P-1", "P-2"])
        self.assertTrue(enough)

    def test_counterexample_str_value_still_works(self):
        card = {"stage": "plan", "domain": "music", "skill": "recommend"}
        passes = [
            {"trace_id": "P-1", "domain": "music", "skill": "recommend",
             "stage_findings": {"plan": "pass"}},
            {"trace_id": "P-2", "domain": "music", "skill": "recommend",
             "stage_findings": {"plan": "pass"}},
        ]
        found, enough = find_counterexamples(card, passes, 2)
        self.assertEqual(found, ["P-1", "P-2"])
        self.assertTrue(enough)


if __name__ == "__main__":
    unittest.main()
