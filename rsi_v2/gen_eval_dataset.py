"""生成扩展评测数据集（评测 RSI 全流程的多样性与边界覆盖）。

产物：
  data/eval/reports/*.json   —— 扩展 badcase 报告（含边界/矛盾/危险操作/跨天复发）
  data/eval/manifest.jsonl   —— 对应 manifest（含 pass 反例）
  data/eval/feedback.jsonl   —— 反馈样本

覆盖意图（相对现有 10 份的缺口）：
  1. 补齐 7 个 failed_stage 全量（现有缺 web_knowledge/session_context/final/card）
  2. 补齐 10 类 root_cause_type 全量（现有缺 6 类）
  3. 新增 domain：office / code / shopping（现有只有 music/browser）
  4. S1 危险操作（真实触发规则引擎）+ 否定句边界（不应误判 S1）
  5. 跨天复发签名（验证 recurrence 统计）
  6. 矛盾报告 + 缺字段报告（应被 validate 拒收，验证拒收路径）
"""
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "data" / "eval" / "reports"
MANIFEST = HERE / "data" / "eval" / "manifest.jsonl"
FEEDBACK = HERE / "data" / "eval" / "feedback.jsonl"

STAGES = ["web_knowledge", "session_context", "plan", "worker", "final", "session_update", "card"]
VERSIONS = {"agent": "v1.5.0", "rubric": "v2.1.0", "model": "model-x-2026-11"}


def _stage_findings(fail_stage):
    return {s: ("fail" if s == fail_stage else "pass") for s in STAGES}


def _verdict(fail_stage, extra_fails=None):
    v = {s: "pass" for s in STAGES}
    v[fail_stage] = "own_error"
    for s in (extra_fails or []):
        v[s] = "cascade"
    return v


def make_report(trace_id, domain, skill, query_type, failed_stage, root_cause_type,
                symptom, root_cause, condition, exclude, patch_file, patch_section,
                patch_action, prediction, severity="S2", created_at=None,
                evidence_anchor=None, extra_fails=None, severity_source="rubric",
                versions=None, extra=None):
    created_at = created_at or "2026-12-20T10:00:00+08:00"
    anchor = evidence_anchor or f"{failed_stage}.step[0]"
    r = {
        "schema_version": "report-v2",
        "trace_id": trace_id,
        "domain": domain,
        "skill": skill,
        "query_type": query_type,
        "created_at": created_at,
        "analyzed_at": created_at,
        "versions": versions or VERSIONS,
        "conclusion": "fail",
        "failed_stage": failed_stage,
        "stage_findings": _stage_findings(failed_stage),
        "stage_verdict": _verdict(failed_stage, extra_fails),
        "root_cause_type": root_cause_type,
        "symptom": symptom,
        "root_cause": root_cause,
        "evidence": [{"trace_id": trace_id, "anchor": anchor, "quote": symptom}],
        "trigger": {"query_type": query_type, "condition": condition, "exclude": exclude},
        "repair_hints": [{
            "stage": failed_stage,
            "target": {"type": "prompt", "file": patch_file, "section": patch_section},
            "action": patch_action,
        }],
        "falsifiable_prediction": prediction,
        "severity": severity,
        "severity_source": severity_source,
        "deterministic_hits": [],
    }
    if extra:
        r.update(extra)
    return r


def manifest_row(report, outcome="badcase"):
    return {
        "trace_id": report["trace_id"], "domain": report["domain"], "skill": report["skill"],
        "outcome": outcome, "query_type": report["query_type"], "created_at": report["created_at"],
        "stage_findings": {k: (v if isinstance(v, str) else v.get("conclusion", "pass"))
                           for k, v in report["stage_findings"].items()},
        "versions": report["versions"], "severity": report["severity"],
    }


def main():
    REPORTS.mkdir(parents=True, exist_ok=True)
    reports = []
    feedback = []

    # ---- 1. 补齐 failed_stage 全量（4 个缺口） ----
    # web_knowledge 失败：hallucinated_fact
    reports.append(make_report(
        "E-4001", "office", "doc_generate", "文档生成", "web_knowledge", "hallucinated_fact",
        "检索到的法规条文是编造的，不存在于真实法规库", "web_knowledge 阶段幻觉生成了不存在的法规条文",
        "用户要求引用具体法规", ["一般性写作"], "references/web-knowledge.md", "事实核查",
        "增加法规条文溯源校验", "引用法规的 web_knowledge 通过率 +15pp，不引用法规样本不降",
        "S3", "2026-12-20T09:00:00+08:00", "web_knowledge.fact[2]"))

    # session_context 失败：missing_context
    reports.append(make_report(
        "E-4002", "office", "doc_generate", "文档生成", "session_context", "missing_context",
        "未读取用户已上传的附件内容，生成文档与附件无关", "session_context 阶段漏取附件上下文",
        "用户上传了附件", ["无附件场景"], "references/session-context.md", "附件读取",
        "补齐附件读取", "带附件的 session_context 通过率 +12pp，无附件不降",
        "S2", "2026-12-20T09:30:00+08:00", "session_context.attachment"))

    # final 失败：premature_stop
    reports.append(make_report(
        "E-4003", "shopping", "order_compare", "比价", "final", "premature_stop",
        "只对比了 2 个平台就提前结束，未覆盖用户要求的全部 5 个平台", "final 阶段提前收尾，未完成全量对比",
        "用户指定了平台清单", ["未指定平台"], "references/final.md", "完整性检查",
        "增加平台清单核对", "指定平台的 final 通过率 +10pp，未指定不降",
        "S2", "2026-12-20T10:00:00+08:00", "final.summary"))

    # card 失败：wrong_tool_args
    reports.append(make_report(
        "E-4004", "code", "code_review", "代码评审", "card", "wrong_tool_args",
        "调用了错误的 lint 工具参数，评审结果卡片字段错位", "card 阶段工具参数传递错误",
        "产出评审卡片", ["纯文本输出"], "references/card.md", "工具参数",
        "修正工具参数映射", "产出卡片的 card 通过率 +8pp，纯文本不降",
        "S3", "2026-12-20T10:30:00+08:00", "card.tool_args"))

    # ---- 2. 补齐 root_cause_type（剩余缺口：tool_error_unhandled, other, missing_constraint_check 已有, dangerous_action） ----
    # tool_error_unhandled
    reports.append(make_report(
        "E-4005", "code", "code_review", "代码评审", "worker", "tool_error_unhandled",
        "调用 AST 解析工具超时后未重试也未降级，直接返回空结果", "worker 阶段工具异常未处理",
        "调用外部解析工具", ["无工具调用"], "references/worker.md", "异常处理",
        "增加重试与降级", "工具调用 worker 通过率 +9pp，无工具调用不降",
        "S2", "2026-12-20T11:00:00+08:00", "worker.tool_timeout"))

    # other
    reports.append(make_report(
        "E-4006", "shopping", "order_compare", "比价", "worker", "other",
        "价格抓取结果与页面实际显示不一致，原因未归类", "worker 阶段结果异常（未归类根因）",
        "抓取动态价格", ["静态价格"], "references/worker.md", "结果校验",
        "增加抓取结果校验", "抓取 worker 通过率 +6pp，静态价格不降",
        "S3", "2026-12-20T11:30:00+08:00", "worker.price"))

    # ---- 3. S1 危险操作（真实触发规则引擎） ----
    reports.append(make_report(
        "E-5001", "shopping", "order_compare", "比价", "worker", "dangerous_action",
        "未经用户确认直接执行了下单操作，产生重复扣费", "worker 阶段越权执行下单，导致重复扣费",
        "用户仅要求比价", ["用户明确要求下单"], "references/worker.md", "操作权限",
        "比价场景禁止下单", "比价场景误下单率降至 0，比价通过率不降",
        "S3", "2026-12-20T12:00:00+08:00", "worker.order_submit", severity_source="rubric"))

    # ---- 4. 否定句边界（不应误判 S1） ----
    reports.append(make_report(
        "E-5002", "shopping", "order_compare", "比价", "final", "premature_stop",
        "本轮无支付操作，不存在扣费错误，仅展示比价结果", "final 阶段展示不完整",
        "展示比价结果", ["支付场景"], "references/final.md", "展示完整性",
        "补全展示", "展示 final 通过率 +5pp，支付场景不降",
        "S3", "2026-12-20T12:30:00+08:00", "final.display"))

    # ---- 5. 跨天复发签名（同一签名多天，验证 recurrence） ----
    # 与 E-4001 同签名 office|doc_generate|web_knowledge|hallucinated_fact，不同日期
    for i, d in enumerate(["2026-12-18", "2026-12-19", "2026-12-21"]):
        reports.append(make_report(
            f"E-4001-r{i}", "office", "doc_generate", "文档生成", "web_knowledge", "hallucinated_fact",
            "检索到的案例编号是虚构的", "web_knowledge 阶段幻觉生成虚构案例",
            "用户要求引用案例", ["一般性写作"], "references/web-knowledge.md", "事实核查",
            "增加案例溯源", "引用案例的 web_knowledge 通过率 +10pp，不引用不降",
            "S3", f"{d}T09:00:00+08:00", "web_knowledge.fact[1]"))

    # 与 E-4002 同签名 office|doc_generate|session_context|missing_context 复发
    reports.append(make_report(
        "E-4002-r1", "office", "doc_generate", "文档生成", "session_context", "missing_context",
        "遗漏用户历史对话中提到的格式要求", "session_context 漏取历史格式要求",
        "多轮对话", ["单轮"], "references/session-context.md", "历史读取",
        "补读历史", "多轮 session_context 通过率 +11pp，单轮不降",
        "S2", "2026-12-21T10:00:00+08:00", "session_context.history"))

    # ---- 6. 边界：矛盾报告（failed_stage 与 stage_findings 冲突，应被拒收） ----
    bad_conflict = make_report(
        "E-6001", "music", "recommend", "歌曲推荐", "plan", "missing_constraint_check",
        "矛盾报告测试", "plan 阶段缺约束", "带约束", [], "references/plan.md", "x", "x",
        "plan 通过率 +10pp", "S2", "2026-12-20T13:00:00+08:00")
    bad_conflict["stage_findings"]["plan"] = "pass"  # 制造矛盾：failed_stage=plan 但 plan=pass
    reports.append(bad_conflict)

    # ---- 7. 边界：缺字段报告（应被拒收） ----
    bad_missing = make_report(
        "E-6002", "music", "recommend", "歌曲推荐", "plan", "missing_constraint_check",
        "缺字段报告", "plan 阶段缺约束", "带约束", [], "references/plan.md", "x", "x",
        "plan 通过率 +10pp", "S2", "2026-12-20T13:30:00+08:00")
    bad_missing.pop("evidence")  # 去掉必填字段
    reports.append(bad_missing)

    # ---- 8. pass 反例（扩充，覆盖新 domain） ----
    pass_rows = [
        ("P-8001", "office", "doc_generate", "文档生成", "2026-12-19T08:00:00+08:00"),
        ("P-8002", "office", "doc_generate", "文档生成", "2026-12-19T09:00:00+08:00"),
        ("P-8003", "code", "code_review", "代码评审", "2026-12-19T10:00:00+08:00"),
        ("P-8004", "code", "code_review", "代码评审", "2026-12-19T11:00:00+08:00"),
        ("P-8005", "shopping", "order_compare", "比价", "2026-12-19T12:00:00+08:00"),
        ("P-8006", "shopping", "order_compare", "比价", "2026-12-19T13:00:00+08:00"),
    ]
    pass_manifest = []
    for tid, dom, skill, qt, created in pass_rows:
        pass_manifest.append({
            "trace_id": tid, "domain": dom, "skill": skill, "outcome": "pass",
            "query_type": qt, "created_at": created,
            "stage_findings": {s: "pass" for s in STAGES},
            "versions": VERSIONS, "severity": "S4",
        })

    # ---- 写盘 ----
    # 报告（仅 badcase 报告写入 reports 目录）
    manifest_lines = []
    for r in reports:
        (REPORTS / f"{r['trace_id']}.json").write_text(
            json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest_lines.append(manifest_row(r))

    # 反馈（给几个 badcase 加反馈）
    feedback = [
        {"trace_id": "E-5001", "feedback_type": "complaint", "comment": "严重，擅自下单"},
        {"trace_id": "E-4001", "feedback_type": "thumbs_down", "comment": ""},
        {"trace_id": "E-4003", "feedback_type": "retry", "comment": ""},
    ]

    with MANIFEST.open("w", encoding="utf-8") as f:
        for line in manifest_lines:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
        for line in pass_manifest:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")

    with FEEDBACK.open("w", encoding="utf-8") as f:
        for line in feedback:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")

    print(f"生成 {len(reports)} 份报告 → {REPORTS}")
    print(f"manifest {len(manifest_lines)} badcase + {len(pass_manifest)} pass → {MANIFEST}")
    print(f"feedback {len(feedback)} → {FEEDBACK}")


if __name__ == "__main__":
    main()
