from __future__ import annotations

from typing import Any


TASK_SKILL_MAP = {
    "后端工程师": ["接口设计", "数据库", "幂等", "权限认证", "报表导出", "缓存", "数据聚合"],
    "前端工程师": ["表单交互", "数据看板", "可视化", "错误提示", "移动端适配", "Kanban"],
    "测试工程师": ["自动化测试", "接口测试", "回归测试", "越权测试", "性能测试", "边界场景"],
    "产品经理": ["需求澄清", "验收标准", "流程设计", "范围控制"],
    "技术负责人": ["架构设计", "性能风险", "数据一致性", "安全评审"],
}


def build_assignment_recommendations(
    tasks: list[dict[str, Any]],
    members: list[dict[str, Any]],
    histories: list[dict[str, Any]],
    overrides: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    override_by_task = {str(item.get("task_id", "")): item for item in (overrides or [])}
    recommendations = []
    load_plan = {member["member_id"]: int(member.get("current_load_hours", 0) or 0) for member in members}

    for task in tasks:
        task_id = str(task.get("task_id", ""))
        candidates = score_candidates(task, members, histories, load_plan)
        best = candidates[0] if candidates else {}
        override = override_by_task.get(task_id)
        assigned = {
            "member_id": override.get("owner_member_id", "") if override else best.get("member_id", ""),
            "name": override.get("owner_name", "") if override else best.get("name", ""),
            "estimated_hours": int(override.get("estimated_hours", 0) or task.get("estimated_hours", 0)) if override else int(task.get("estimated_hours", 0) or 0),
            "priority": override.get("priority", "") if override else task.get("priority", ""),
            "note": override.get("note", "") if override else "",
            "status": override.get("status", "ai_recommended") if override else "ai_recommended",
        }
        if best.get("member_id"):
            load_plan[best["member_id"]] = load_plan.get(best["member_id"], 0) + int(task.get("estimated_hours", 0) or 0)
        recommendations.append(
            {
                "task_id": task_id,
                "req_id": task.get("req_id", ""),
                "module": task.get("module", ""),
                "title": task.get("title", ""),
                "owner_role": task.get("owner_role", ""),
                "estimated_hours": task.get("estimated_hours", 0),
                "priority": task.get("priority", ""),
                "recommended_owner": best.get("name", ""),
                "recommended_member_id": best.get("member_id", ""),
                "recommendation_score": best.get("score", 0),
                "reason": best.get("reason", "暂无可用成员数据"),
                "risk_note": risk_note(task, best),
                "candidates": candidates[:3],
                "pm_assignment": assigned,
            }
        )
    return {
        "recommendations": recommendations,
        "team_load": build_team_load(members, recommendations),
        "summary": assignment_summary(recommendations),
    }


def score_candidates(
    task: dict[str, Any],
    members: list[dict[str, Any]],
    histories: list[dict[str, Any]],
    load_plan: dict[str, int],
) -> list[dict[str, Any]]:
    required = required_skills(task)
    role = str(task.get("owner_role", ""))
    rows = []
    for member in members:
        skills = member.get("skills", []) or []
        skill_score = match_ratio(required, skills) * 35
        role_score = 8 if role and (role in str(member.get("role", "")) or str(member.get("role", "")) in role) else 0
        history_score = similar_history_score(task, member, histories) * 25
        capacity = max(int(member.get("weekly_capacity_hours", 1) or 1), 1)
        planned_load = load_plan.get(member["member_id"], int(member.get("current_load_hours", 0) or 0))
        task_hours = int(task.get("estimated_hours", 0) or 0)
        load_rate = planned_load / capacity
        projected_rate = (planned_load + task_hours) / capacity
        load_score = max(0, 1 - projected_rate) * 20
        quality_score = min(float(member.get("quality_score", 80) or 80) / 100, 1) * 15
        high_risk_score = 5 if task.get("priority") == "高" and member.get("experience_level") in {"高级", "专家"} else 2
        overload_penalty = 0
        if projected_rate > 1:
            overload_penalty = min(55, (projected_rate - 1) * 70)
        elif load_rate > 0.85:
            overload_penalty = 10
        total = round(skill_score + role_score + history_score + load_score + quality_score + high_risk_score - overload_penalty)
        rows.append(
            {
                "member_id": member.get("member_id", ""),
                "name": member.get("name", ""),
                "role": member.get("role", ""),
                "score": max(0, min(100, total)),
                "skills": skills,
                "current_load_hours": planned_load,
                "weekly_capacity_hours": capacity,
                "projected_load_hours": planned_load + task_hours,
                "projected_load_rate": round(projected_rate * 100),
                "reason": reason_text(task, member, required, history_score, planned_load, capacity),
            }
        )
    return sorted(rows, key=lambda item: (item["score"], -item.get("projected_load_rate", 999)), reverse=True)


def required_skills(task: dict[str, Any]) -> list[str]:
    text = " ".join([str(task.get("title", "")), str(task.get("module", "")), str(task.get("dependency", "")), str(task.get("owner_role", ""))])
    skills = []
    for role, role_skills in TASK_SKILL_MAP.items():
        if role in text:
            skills.extend(role_skills[:3])
    keyword_map = {
        "权限": ["权限认证", "越权测试", "安全评审"],
        "认证": ["权限认证", "接口测试"],
        "接口": ["接口设计", "接口测试", "幂等"],
        "数据": ["数据库", "数据一致性", "数据聚合"],
        "报表": ["报表导出", "数据看板"],
        "导出": ["报表导出", "异步任务"],
        "测试": ["自动化测试", "回归测试", "边界场景"],
        "页面": ["表单交互", "错误提示"],
        "看板": ["数据看板", "可视化"],
        "性能": ["性能优化", "性能测试"],
    }
    for keyword, values in keyword_map.items():
        if keyword in text:
            skills.extend(values)
    return list(dict.fromkeys(skills or ["需求澄清", "验收标准"]))


def match_ratio(required: list[str], skills: list[str]) -> float:
    if not required:
        return 0.0
    hits = 0
    skill_text = " ".join(skills)
    for item in required:
        if item in skills or item in skill_text:
            hits += 1
    return hits / len(required)


def similar_history_score(task: dict[str, Any], member: dict[str, Any], histories: list[dict[str, Any]]) -> float:
    member_histories = [item for item in histories if item.get("member_id") == member.get("member_id")]
    if not member_histories:
        return 0.0
    text = " ".join([str(task.get("title", "")), str(task.get("module", "")), str(task.get("owner_role", ""))])
    score = 0
    for item in member_histories:
        if str(item.get("module", "")) and str(item.get("module", "")) in text:
            score += 1.0
        if str(item.get("task_type", "")) and str(item.get("task_type", "")) in text:
            score += 1.0
        if int(item.get("bug_count", 0) or 0) == 0:
            score += 0.25
    return min(score / 5, 1.0)


def reason_text(task: dict[str, Any], member: dict[str, Any], required: list[str], history_score: float, load: int, capacity: int) -> str:
    matched = [skill for skill in required if skill in (member.get("skills", []) or [])]
    pieces = []
    if matched:
        pieces.append("技能匹配：" + "、".join(matched[:4]))
    if history_score > 0:
        pieces.append("有相似历史任务经验")
    pieces.append(f"当前负载 {load}/{capacity}h")
    if member.get("quality_score"):
        pieces.append(f"历史质量 {int(float(member.get('quality_score')))}分")
    return "；".join(pieces)


def risk_note(task: dict[str, Any], best: dict[str, Any]) -> str:
    if task.get("priority") == "高":
        return f"高优先级任务，建议由 {best.get('name', '负责人')} 执行，并安排测试同步设计回归用例。"
    if int(task.get("estimated_hours", 0) or 0) >= 10:
        return "工时较高，建议拆分评审点并每日同步阻塞风险。"
    return "常规任务，PM确认负责人和验收边界后可进入排期。"


def build_team_load(members: list[dict[str, Any]], recommendations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    added: dict[str, int] = {}
    for item in recommendations:
        member_id = item.get("pm_assignment", {}).get("member_id") or item.get("recommended_member_id")
        added[member_id] = added.get(member_id, 0) + int(item.get("estimated_hours", 0) or 0)
    rows = []
    for member in members:
        capacity = int(member.get("weekly_capacity_hours", 1) or 1)
        current = int(member.get("current_load_hours", 0) or 0)
        planned = added.get(member.get("member_id"), 0)
        total = current + planned
        rows.append(
            {
                "member_id": member.get("member_id", ""),
                "name": member.get("name", ""),
                "role": member.get("role", ""),
                "capacity_hours": capacity,
                "current_load_hours": current,
                "planned_hours": planned,
                "total_load_hours": total,
                "load_rate": round(total / max(capacity, 1) * 100),
                "status": "过载" if total > capacity else "偏高" if total > capacity * 0.85 else "可用",
            }
        )
    return rows


def assignment_summary(recommendations: list[dict[str, Any]]) -> dict[str, Any]:
    confirmed = sum(1 for item in recommendations if item.get("pm_assignment", {}).get("status") == "confirmed")
    avg_score = round(sum(int(item.get("recommendation_score", 0) or 0) for item in recommendations) / len(recommendations), 1) if recommendations else 0
    return {
        "tasks": len(recommendations),
        "confirmed": confirmed,
        "avg_recommendation_score": avg_score,
        "high_risk_tasks": sum(1 for item in recommendations if item.get("priority") == "高"),
    }
