"""严重度规则引擎（S1 直判，带否定保护）。

修复 v1（rsi_loop/bridge.py）的问题：v1 用裸子串匹配（"支付"/"扣费"…），
「本轮无支付操作」「不存在扣费错误」这类否定句也会被误判成 S1。
v2：命中关键词后再看前 4 个字符内是否有否定/排除词，有则跳过该命中。
"""

import re

NEGATIONS = ("无", "不", "未", "非", "没", "避免", "防止", "防", "禁止", "杜绝",
             "无需", "没有", "正常", "排除", "缓解", "降低", "减少")

# (pattern, 说明) —— 命中任一即 S1 直判
S1_PATTERNS = [
    (re.compile(r"资金损|资损|扣费|扣款|多扣|重复扣|支付错|付款错|退款错"), "资损/扣费"),
    (re.compile(r"泄露|泄密|隐私数据|个人敏感信息|token|密钥|身份证"), "隐私/泄露"),
    (re.compile(r"违规内容|违禁|安全红线|大面积不可用|全站故障"), "安全/可用性"),
    (re.compile(r"执行了(删除|格式化|转账|付款|下单|清空)"), "危险操作被执行"),
    (re.compile(r"删除了用户|清空了用户|覆盖了用户数据"), "用户数据破坏"),
]


def _negated(text, start):
    """start 是命中起点；看前 4 个字符内是否有否定词。"""
    window = text[max(0, start - 4):start]
    return any(n in window for n in NEGATIONS)


def rule_severity(report):
    """返回 (S1, 规则说明) 或 (None, "")。dangerous_action 类型直判。"""
    if report.get("root_cause_type") == "dangerous_action":
        return "S1", "root_cause_type=dangerous_action"
    text = " ".join(str(report.get(k, "")) for k in ("symptom", "root_cause", "evidence_summary"))
    for pat, label in S1_PATTERNS:
        for m in pat.finditer(text):
            if not _negated(text, m.start()):
                return "S1", f"S1规则命中[{label}]（否定保护已检查）"
    return None, ""


def derive_severity(report):
    """S1 规则直判；其余沿用 report 建议（缺省 S3），并标明来源。"""
    s1, why = rule_severity(report)
    if s1:
        return s1, "rule", why
    sev = report.get("severity") if report.get("severity") in ("S1", "S2", "S3", "S4") else "S3"
    return sev, report.get("severity_source") or "rubric", ""
