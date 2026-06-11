from typing import Any


VAGUE_WORDS = [
    "快速",
    "稳定",
    "高效",
    "友好",
    "尽可能",
    "实时",
    "及时",
    "大量",
    "简单",
    "方便",
    "美观",
    "良好",
    "可靠",
]

METRIC_HINTS = ["秒", "毫秒", "分钟", "%", "并发", "QPS", "成功率", "错误率", "不少于", "不超过", "至少", "以内"]
EXCEPTION_HINTS = ["失败", "错误", "超时", "为空", "异常", "权限不足", "重复", "无效", "边界"]


def audit_requirements(requirements: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [audit_one(req) for req in requirements]


def audit_one(req: dict[str, Any]) -> dict[str, Any]:
    content = str(req.get("content", ""))
    issues: list[str] = []
    suggestions: list[str] = []

    vague_hits = [word for word in VAGUE_WORDS if word in content]
    if vague_hits:
        issues.append(f"存在模糊词：{', '.join(vague_hits)}")
        suggestions.append("将模糊描述改为可量化指标，例如响应时间、成功率、并发数。")

    if any(word in content for word in ["快速", "稳定", "高效", "实时"]) and not any(
        hint in content for hint in METRIC_HINTS
    ):
        issues.append("缺少量化指标")
        suggestions.append("补充明确指标，例如“响应时间不超过 2 秒”。")

    if any(word in content for word in ["美观", "友好", "良好"]) and not any(
        word in content for word in ["评分", "规范", "验收", "一致"]
    ):
        issues.append("存在不可测试描述")
        suggestions.append("将体验类描述转换为可验收标准，例如布局一致性、字段完整性、错误提示规范。")

    if not any(hint in content for hint in EXCEPTION_HINTS):
        issues.append("未体现异常或边界场景")
        suggestions.append("补充失败、超时、空数据、重复提交或权限不足等场景。")

    score = max(60, 100 - len(issues) * 10)
    risk = "低"
    if score < 80:
        risk = "中"
    if score < 70:
        risk = "高"

    return {
        "req_id": req.get("req_id", ""),
        "audit_method": "本地规则审计",
        "vague_words": "、".join(vague_hits) if vague_hits else "无",
        "metric_status": "缺少量化指标"
        if any(word in content for word in ["快速", "稳定", "高效", "实时"])
        and not any(hint in content for hint in METRIC_HINTS)
        else "未发现明显问题",
        "exception_status": "缺少异常/边界场景"
        if not any(hint in content for hint in EXCEPTION_HINTS)
        else "已体现",
        "issues": issues or ["未发现明显问题"],
        "suggestion": "；".join(suggestions) if suggestions else "需求描述较清晰，可以进入验收标准生成。",
        "audit_score": score,
        "risk_level": risk,
    }
