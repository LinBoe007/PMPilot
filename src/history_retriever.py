from __future__ import annotations

from collections import Counter
from typing import Any

from .rag_retriever import cosine_score, extract_keywords, make_excerpt, text_vector
from .storage import list_knowledge_cases


def case_text(case: dict[str, Any]) -> str:
    return " ".join(
        [
            str(case.get("project_name", "")),
            str(case.get("case_type", "")),
            str(case.get("module", "")),
            str(case.get("title", "")),
            str(case.get("summary", "")),
            str(case.get("risk_reason", "")),
            str(case.get("recommended_action", "")),
            " ".join(case.get("tags", []) if isinstance(case.get("tags"), list) else []),
        ]
    )


def retrieve_history_for_requirement(requirement: dict[str, Any], top_k: int = 3) -> list[dict[str, Any]]:
    query = " ".join(
        [
            str(requirement.get("req_id", "")),
            str(requirement.get("module", "")),
            str(requirement.get("actor", "")),
            str(requirement.get("content", "")),
        ]
    )
    return retrieve_history_cases(query, str(requirement.get("req_id", "REQ")), top_k=top_k)


def retrieve_history_cases(query: str, req_id: str = "REQ", top_k: int = 3, case_type: str | None = None) -> list[dict[str, Any]]:
    cases = list_knowledge_cases(case_type)
    query_vec = text_vector(query)
    query_keywords = set(extract_keywords(query))
    scored = []
    for case in cases:
        text = case_text(case)
        vector = cosine_score(query_vec, text_vector(text))
        keyword_hits = len(query_keywords & set(extract_keywords(text)))
        module_boost = 0.12 if case.get("module") and str(case.get("module")) in query else 0
        impact_boost = {"高": 0.08, "中": 0.04}.get(str(case.get("impact_level")), 0)
        score = vector * 0.68 + min(keyword_hits / 6, 1) * 0.2 + module_boost + impact_boost
        scored.append((score, case))
    ranked = sorted(scored, key=lambda item: item[0], reverse=True)[:top_k]
    results = []
    for index, (score, case) in enumerate(ranked, 1):
        content = case_text(case)
        results.append(
            {
                "evidence_id": f"H-{req_id}-{index:02d}",
                "req_id": req_id,
                "doc_id": case.get("case_id", ""),
                "case_id": case.get("case_id", ""),
                "category": "historical_case",
                "case_type": case.get("case_type", ""),
                "title": case.get("title", ""),
                "content": content,
                "excerpt": make_excerpt(content, 150),
                "score": f"{score:.3f}",
                "query": query,
                "match_reason": history_match_reason(query, case),
                "project_name": case.get("project_name", ""),
                "module": case.get("module", ""),
                "impact_level": case.get("impact_level", ""),
                "affected_modules": case.get("affected_modules", []),
                "rework_hours": case.get("rework_hours", 0),
                "risk_reason": case.get("risk_reason", ""),
                "recommended_action": case.get("recommended_action", ""),
            }
        )
    return results


def history_match_reason(query: str, case: dict[str, Any]) -> str:
    hits = [word for word in extract_keywords(query) if word and word in case_text(case)]
    parts = []
    if hits:
        parts.append("历史关键词命中：" + "、".join(hits[:5]))
    parts.append(f"{case.get('case_type', '历史案例')} / {case.get('impact_level', '中')}影响")
    if case.get("rework_hours"):
        parts.append(f"历史返工 {case.get('rework_hours')}h")
    return "；".join(parts)


def flatten_historical_evidence(contexts_by_req: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    rows = []
    for contexts in contexts_by_req.values():
        rows.extend([item for item in contexts if item.get("category") == "historical_case"])
    return rows


def enhance_change_management(version_compare: dict[str, Any]) -> dict[str, Any]:
    enhanced = []
    similar_cases_all = []
    for item in version_compare.get("changes", []):
        if item.get("status") == "unchanged":
            enhanced.append(item)
            continue
        query = " ".join(
            [
                str(item.get("module", "")),
                str(item.get("status_label", "")),
                str(item.get("old_content", "")),
                str(item.get("new_content", "")),
            ]
        )
        similar = retrieve_history_cases(query, str(item.get("req_id", "CHG")), top_k=2, case_type="历史变更")
        score = change_score(item, similar)
        enriched = {
            **item,
            "similar_change_cases": similar,
            "change_score": score,
            "approval_advice": approval_advice(score),
            "affected_roles": affected_roles(item),
            "regression_scope": regression_scope(item, similar),
        }
        enhanced.append(enriched)
        similar_cases_all.extend(similar)
    summary = dict(version_compare.get("summary", {}))
    high_score = sum(1 for item in enhanced if int(item.get("change_score", 0) or 0) >= 70)
    summary["high_score_changes"] = high_score
    summary["approval_advice"] = "建议进入 CCB 变更审批" if high_score else "PM 评审后可纳入迭代"
    return {
        **version_compare,
        "summary": summary,
        "changes": enhanced,
        "similar_change_cases": similar_cases_all,
        "change_impact_summary": build_enhanced_impact_summary(enhanced),
    }


def change_score(change: dict[str, Any], similar_cases: list[dict[str, Any]]) -> int:
    score = {"高": 38, "中": 24, "低": 12}.get(str(change.get("impact_level")), 16)
    score += {"added": 18, "modified": 14, "removed": 10}.get(str(change.get("status")), 4)
    score += min(int(change.get("estimated_rework_hours", 0) or 0), 40)
    score += min(sum(int(case.get("rework_hours", 0) or 0) for case in similar_cases) // 5, 22)
    text = " ".join([str(change.get("module", "")), str(change.get("old_content", "")), str(change.get("new_content", ""))])
    if any(term in text for term in ["权限", "认证", "安全", "越权", "接口", "API", "数据", "导出", "并发"]):
        score += 12
    return max(0, min(100, score))


def approval_advice(score: int) -> str:
    if score >= 70:
        return "高影响变更，建议进入 CCB 变更审批，并重新确认排期、成本与测试回归范围。"
    if score >= 42:
        return "中影响变更，建议由 PM 组织产品、技术、测试联合评审后纳入迭代。"
    return "低影响变更，可由 PM 审核后直接同步验收标准和测试用例。"


def affected_roles(change: dict[str, Any]) -> list[str]:
    text = " ".join([str(change.get("module", "")), str(change.get("old_content", "")), str(change.get("new_content", ""))])
    roles = ["项目经理", "产品经理", "测试工程师"]
    if any(term in text for term in ["接口", "API", "数据", "权限", "认证", "安全"]):
        roles.extend(["后端工程师", "技术负责人"])
    if any(term in text for term in ["页面", "交互", "看板", "筛选", "提示"]):
        roles.append("前端工程师")
    return list(dict.fromkeys(roles))


def regression_scope(change: dict[str, Any], similar_cases: list[dict[str, Any]]) -> str:
    modules = []
    for case in similar_cases:
        modules.extend(case.get("affected_modules", []) or [])
    if change.get("affected_objects"):
        modules.extend(str(change.get("affected_objects")).replace("、", " ").split())
    modules = list(dict.fromkeys([item for item in modules if item]))[:6]
    if not modules:
        modules = ["验收标准", "测试用例", "WBS任务"]
    return "、".join(modules)


def build_enhanced_impact_summary(changes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for item in changes:
        if item.get("status") == "unchanged":
            continue
        rows.append(
            {
                "req_id": item.get("req_id", ""),
                "status": item.get("status_label", ""),
                "impact_level": item.get("impact_level", ""),
                "change_score": item.get("change_score", 0),
                "rework_hours": item.get("estimated_rework_hours", 0),
                "approval_advice": item.get("approval_advice", ""),
                "regression_scope": item.get("regression_scope", ""),
            }
        )
    return rows
