import os
from typing import Any

from .json_utils import extract_json
from .llm_client import QwenLLM
from .requirement_auditor import audit_one


ISSUE_TYPES = [
    "模糊表述",
    "不可验收",
    "缺少角色",
    "缺少触发条件",
    "缺少异常流程",
    "缺少数据规则",
    "缺少权限约束",
    "缺少性能指标",
    "缺少安全/隐私要求",
    "范围边界不清",
    "与其他需求冲突",
    "依赖关系不明确",
    "解决方案过度限定",
    "重复需求",
]

OUTPUT_FIELDS = [
    "quality_score",
    "issues",
    "missing_information",
    "clarification_questions",
    "acceptance_criteria",
    "rewrite_suggestion",
]

SYSTEM_PROMPT = """你是资深项目经理和需求评审专家。
只评估用户给出的一条软件需求，重点关注需求是否清晰、可验收、可测试、边界完整、风险可控。
必须输出合法 JSON，不要输出解释性文字。"""


def reqeval_profile(llm_available: bool) -> dict[str, Any]:
    current_mode = "通用模型模式" if llm_available else "本地规则兜底"
    return {
        "module_name": "需求质量评估",
        "current_mode": current_mode,
        "current_model": os.getenv("QWEN_MODEL", "qwen-plus") if llm_available else "本地规则评估器",
        "future_model": os.getenv("REQEVAL_TARGET_MODEL", "ReqEval-Qwen"),
        "fine_tuned_ready": False,
        "replaceable_contract": True,
        "scope": "单条需求质量评估、问题识别、澄清问题、验收标准初稿和改写建议。",
        "output_fields": OUTPUT_FIELDS,
        "issue_types": ISSUE_TYPES,
    }


def evaluate_requirement_quality(
    requirement: dict[str, Any],
    project_context: str = "",
    contexts: list[dict[str, Any]] | None = None,
    llm: QwenLLM | None = None,
) -> dict[str, Any]:
    if llm:
        try:
            result = evaluate_with_llm(requirement, project_context, contexts or [], llm)
            if result:
                return result
        except Exception:
            pass
    return evaluate_with_rules(requirement, project_context, contexts or [], llm_available=bool(llm))


def evaluate_with_llm(
    requirement: dict[str, Any],
    project_context: str,
    contexts: list[dict[str, Any]],
    llm: QwenLLM,
) -> dict[str, Any]:
    context_excerpt = "\n".join(
        f"- {item.get('title', item.get('evidence_id', '依据'))}: {item.get('excerpt', item.get('content', ''))}"
        for item in contexts[:4]
    )
    prompt = f"""
项目背景：
{project_context or "未提供具体项目背景，请按通用软件项目管理规范评估。"}

需求：
{requirement.get("req_id", "")}｜{requirement.get("module", "通用模块")}｜{requirement.get("content", "")}

可引用依据：
{context_excerpt or "暂无历史依据。"}

请输出如下 JSON Schema：
{{
  "quality_score": 0-100,
  "risk_level": "低|中|高|关键",
  "issues": [
    {{
      "type": "必须从固定问题类型中选择：{", ".join(ISSUE_TYPES)}",
      "severity": "low|medium|high|critical",
      "description": "问题说明"
    }}
  ],
  "missing_information": ["缺失信息"],
  "clarification_questions": ["需要 PM 或业务方确认的问题"],
  "acceptance_criteria": ["可测试的验收标准初稿"],
  "rewrite_suggestion": "改写后的需求建议"
}}
"""
    data = extract_json(llm.chat(SYSTEM_PROMPT, prompt), default={})
    if not isinstance(data, dict):
        return {}
    return normalize_evaluation(data, requirement, mode="generic-llm", llm_available=True)


def evaluate_with_rules(
    requirement: dict[str, Any],
    project_context: str,
    contexts: list[dict[str, Any]],
    llm_available: bool = False,
) -> dict[str, Any]:
    audit = audit_one(requirement)
    content = str(requirement.get("content", ""))
    issues = [item for item in audit.get("issues", []) if item != "未发现明显问题"]
    if is_broad_requirement(content):
        issues.append("需求目标过于笼统，缺少具体对象、触发规则和处理方式。")
    if lacks_trigger_condition(content):
        issues.append("缺少触发条件，无法判断需求在什么业务状态下生效。")
    if lacks_role(content):
        issues.append("缺少角色，无法判断哪些用户或管理人员适用该需求。")
    typed_issues = [issue_from_text(item) for item in issues]
    typed_issues = unique_issues(typed_issues)
    if not typed_issues:
        typed_issues = [
            {
                "type": "范围边界不清",
                "severity": "low",
                "description": "当前需求未发现明显质量问题，建议补充验收边界后进入排期。",
            }
        ]
    score = min(int(audit.get("audit_score", 80) or 80), max(45, 100 - len(typed_issues) * 11))
    risk_level = "低"
    if score < 82:
        risk_level = "中"
    if score < 70:
        risk_level = "高"
    if score < 55:
        risk_level = "关键"
    data = {
        "quality_score": score,
        "risk_level": risk_level,
        "issues": typed_issues,
        "missing_information": missing_information(typed_issues),
        "clarification_questions": clarification_questions(requirement, typed_issues),
        "acceptance_criteria": rule_acceptance_criteria(requirement, typed_issues),
        "rewrite_suggestion": rewrite_suggestion(requirement, typed_issues),
    }
    return normalize_evaluation(data, requirement, mode="rule-fallback", llm_available=llm_available)


def normalize_evaluation(
    data: dict[str, Any],
    requirement: dict[str, Any],
    mode: str,
    llm_available: bool,
) -> dict[str, Any]:
    score = clamp_score(data.get("quality_score", data.get("score", 80)))
    issues = normalize_issues(data.get("issues"), score)
    if not issues:
        issues = [
            {
                "type": "范围边界不清",
                "severity": severity_from_score(score),
                "description": "未识别到明确问题，建议 PM 复核角色、触发条件和验收边界。",
            }
        ]
    result = {
        "req_id": requirement.get("req_id", ""),
        "module": requirement.get("module", "通用模块"),
        "requirement": requirement.get("content", ""),
        "quality_score": score,
        "risk_level": normalize_risk(data.get("risk_level"), score),
        "issues": issues,
        "missing_information": normalize_string_list(data.get("missing_information")) or missing_information(issues),
        "clarification_questions": normalize_string_list(data.get("clarification_questions"))
        or clarification_questions(requirement, issues),
        "acceptance_criteria": normalize_string_list(data.get("acceptance_criteria"))
        or rule_acceptance_criteria(requirement, issues),
        "rewrite_suggestion": str(data.get("rewrite_suggestion") or rewrite_suggestion(requirement, issues)).strip(),
        "mode": mode,
        "model_profile": reqeval_profile(llm_available),
    }
    return result


def normalize_issues(value: Any, score: int) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []
    normalized: list[dict[str, str]] = []
    for item in value[:6]:
        if isinstance(item, str):
            normalized.append(issue_from_text(item, severity_from_score(score)))
            continue
        if not isinstance(item, dict):
            continue
        issue_type = str(item.get("type") or item.get("issue_type") or "范围边界不清").strip()
        if issue_type not in ISSUE_TYPES:
            issue_type = closest_issue_type(issue_type)
        severity = normalize_severity(item.get("severity"), score)
        description = str(item.get("description") or item.get("reason") or issue_type).strip()
        normalized.append({"type": issue_type, "severity": severity, "description": description})
    return normalized


def issue_from_text(text: str, severity: str = "medium") -> dict[str, str]:
    issue_type = closest_issue_type(text)
    return {"type": issue_type, "severity": severity, "description": str(text).strip()}


def closest_issue_type(text: str) -> str:
    value = str(text)
    if "模糊" in value or "笼统" in value:
        return "模糊表述"
    if "触发" in value or "生效" in value:
        return "缺少触发条件"
    if "量化" in value or "性能" in value or "响应" in value:
        return "缺少性能指标"
    if "不可" in value or "测试" in value or "验收" in value:
        return "不可验收"
    if "异常" in value or "边界" in value or "失败" in value:
        return "缺少异常流程"
    if "角色" in value:
        return "缺少角色"
    if "权限" in value:
        return "缺少权限约束"
    if "数据" in value or "口径" in value:
        return "缺少数据规则"
    return "范围边界不清"


def is_broad_requirement(content: str) -> bool:
    compact = content.strip()
    broad_terms = ["支持", "具备", "提供", "实现", "能够"]
    abstract_terms = ["功能", "能力", "模块", "机制", "管理"]
    return (
        len(compact) < 42
        and any(term in compact for term in broad_terms)
        and any(term in compact for term in abstract_terms)
        and not any(mark in compact for mark in ["当", "如果", "超过", "小于", "大于", "记录", "拒绝", "提示"])
    )


def lacks_trigger_condition(content: str) -> bool:
    trigger_terms = ["当", "如果", "在", "后", "时", "触发", "提交", "检测到", "超过", "失败", "超时"]
    return not any(term in content for term in trigger_terms)


def lacks_role(content: str) -> bool:
    role_terms = ["学生", "教师", "管理员", "监考", "用户", "考生", "PM", "业务方", "角色", "人员"]
    return not any(term in content for term in role_terms)


def missing_information(issues: list[dict[str, str]]) -> list[str]:
    mapping = {
        "模糊表述": "缺少可量化指标或明确判断口径。",
        "不可验收": "缺少可观察的输入、动作和预期结果。",
        "缺少角色": "缺少适用角色和使用权限说明。",
        "缺少触发条件": "缺少业务触发条件和前置状态。",
        "缺少异常流程": "缺少失败、超时、重复提交、空数据等处理规则。",
        "缺少数据规则": "缺少字段口径、数据来源、统计范围或一致性要求。",
        "缺少权限约束": "缺少角色权限、越权拦截和审计记录要求。",
        "缺少性能指标": "缺少响应时间、并发量、成功率或错误率阈值。",
        "缺少安全/隐私要求": "缺少敏感数据保护、日志审计或隐私授权要求。",
    }
    rows = [mapping.get(item.get("type", ""), "缺少范围边界、依赖或验收口径。") for item in issues]
    return unique_keep_order(rows)[:5]


def clarification_questions(requirement: dict[str, Any], issues: list[dict[str, str]]) -> list[str]:
    req_id = requirement.get("req_id", "该需求")
    questions = []
    issue_types = {item.get("type") for item in issues}
    if "缺少性能指标" in issue_types or "模糊表述" in issue_types:
        questions.append(f"{req_id} 的成功标准是否有响应时间、并发量、成功率或错误率阈值？")
    if "缺少异常流程" in issue_types:
        questions.append(f"{req_id} 在失败、超时、重复提交或空数据时应如何处理？")
    if "缺少权限约束" in issue_types or "缺少角色" in issue_types:
        questions.append(f"{req_id} 适用于哪些角色，哪些角色必须被限制或记录审计日志？")
    if "缺少数据规则" in issue_types:
        questions.append(f"{req_id} 涉及的数据口径、来源、刷新频率和导出范围是什么？")
    questions.append(f"{req_id} 是否存在不纳入本期范围的边界或依赖条件？")
    return unique_keep_order(questions)[:4]


def rule_acceptance_criteria(requirement: dict[str, Any], issues: list[dict[str, str]]) -> list[str]:
    req_id = requirement.get("req_id", "需求")
    content = str(requirement.get("content", "")).rstrip("。")
    criteria = [
        f"当满足业务前置条件时，系统应按 {req_id} 的规则完成处理，并返回可观察的结果。",
        f"验收时应覆盖 {req_id} 的正常流程、失败流程、权限不足和边界数据场景。",
    ]
    issue_types = {item.get("type") for item in issues}
    if "缺少性能指标" in issue_types or "模糊表述" in issue_types:
        criteria.append("涉及性能或体验描述时，应补充响应时间、成功率、并发量或错误率阈值。")
    if "缺少权限约束" in issue_types:
        criteria.append("未授权角色访问该能力时，系统应拒绝操作并记录审计日志。")
    if content:
        criteria.append(f"PM 确认后的需求表述应保留原始目标：{content}。")
    return criteria[:4]


def rewrite_suggestion(requirement: dict[str, Any], issues: list[dict[str, str]]) -> str:
    content = str(requirement.get("content", "")).rstrip("。")
    if not content:
        return "请补充需求目标、角色、触发条件、业务规则、异常处理和验收指标。"
    additions = []
    issue_types = {item.get("type") for item in issues}
    if "模糊表述" in issue_types or "缺少性能指标" in issue_types:
        additions.append("补充量化指标")
    if "缺少异常流程" in issue_types:
        additions.append("明确失败、超时、重复提交和空数据处理")
    if "缺少权限约束" in issue_types:
        additions.append("明确角色权限和审计要求")
    if "缺少数据规则" in issue_types:
        additions.append("明确数据口径和统计范围")
    suffix = "；".join(additions) or "补充验收边界和责任角色"
    return f"{content}；同时需要{suffix}。"


def normalize_string_list(value: Any) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()][:6]


def normalize_severity(value: Any, score: int) -> str:
    text = str(value or "").strip().lower()
    if text in {"low", "medium", "high", "critical"}:
        return text
    if text in {"低", "一般"}:
        return "low"
    if text in {"中", "中等"}:
        return "medium"
    if text in {"高", "严重"}:
        return "high"
    if text in {"关键", "致命"}:
        return "critical"
    return severity_from_score(score)


def normalize_risk(value: Any, score: int) -> str:
    text = str(value or "").strip()
    if text in {"低", "中", "高", "关键"}:
        return text
    if score < 55:
        return "关键"
    if score < 70:
        return "高"
    if score < 82:
        return "中"
    return "低"


def severity_from_score(score: int) -> str:
    if score < 55:
        return "critical"
    if score < 70:
        return "high"
    if score < 82:
        return "medium"
    return "low"


def clamp_score(value: Any) -> int:
    try:
        return max(0, min(100, int(round(float(value)))))
    except (TypeError, ValueError):
        return 80


def unique_keep_order(values: list[str]) -> list[str]:
    seen = set()
    rows = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        rows.append(value)
    return rows


def unique_issues(values: list[dict[str, str]]) -> list[dict[str, str]]:
    seen = set()
    rows = []
    for value in values:
        key = (value.get("type", ""), value.get("description", ""))
        if key in seen:
            continue
        seen.add(key)
        rows.append(value)
    return rows
