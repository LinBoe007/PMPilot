from __future__ import annotations

from typing import Any

from .assignment_engine import build_assignment_recommendations
from .traceability import coverage_rate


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

SECURITY_TERMS = ["登录", "认证", "权限", "角色", "安全", "越权", "审计", "日志"]
API_TERMS = ["接口", "API", "幂等", "重复提交", "状态更新", "批量", "聚合"]
DATA_TERMS = ["数据", "统计", "看板", "报表", "导出", "一致性", "指标"]
REALTIME_TERMS = ["实时", "及时", "提醒", "通知", "响应"]
SCOPE_TERMS = ["支持", "可以", "尽可能", "大量", "快速", "稳定", "良好", "友好", "方便", "安全"]


def build_pm_analysis(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
    acceptance_criteria: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    traceability: list[dict[str, Any]],
    contexts_by_req: dict[str, list[dict[str, Any]]],
    team_members: list[dict[str, Any]] | None = None,
    member_history: list[dict[str, Any]] | None = None,
    assignment_overrides: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    review_queue = build_review_queue(requirements, audits)
    task_breakdown = build_task_breakdown(requirements, audits)
    risk_matrix = build_risk_matrix(requirements, audits, contexts_by_req)
    clarification_questions = build_clarification_questions(requirements, audits)
    scope_control = build_scope_control(requirements, audits)
    wbs_plan = build_wbs_plan(task_breakdown)
    gantt_plan = build_gantt_plan(wbs_plan)
    change_impact = build_change_impact(
        requirements,
        audits,
        task_breakdown,
        acceptance_criteria,
        test_cases,
        risk_matrix,
    )
    stakeholder_matrix = build_stakeholder_matrix(requirements, task_breakdown, clarification_questions)
    document_sections = build_document_sections(
        requirements,
        audits,
        task_breakdown,
        risk_matrix,
        stakeholder_matrix,
        scope_control,
    )
    control_tower = build_control_tower(
        requirements,
        audits,
        task_breakdown,
        risk_matrix,
        scope_control,
        traceability,
    )
    pm_dashboard = build_pm_dashboard(
        requirements=requirements,
        audits=audits,
        review_queue=review_queue,
        task_breakdown=task_breakdown,
        scope_control=scope_control,
        traceability=traceability,
    )
    assignment_recommendations = build_assignment_recommendations(
        task_breakdown,
        team_members or [],
        member_history or [],
        assignment_overrides or [],
    )
    return {
        "pm_dashboard": pm_dashboard,
        "review_queue": review_queue,
        "task_breakdown": task_breakdown,
        "risk_matrix": risk_matrix,
        "clarification_questions": clarification_questions,
        "scope_control": scope_control,
        "wbs_plan": wbs_plan,
        "gantt_plan": gantt_plan,
        "change_impact": change_impact,
        "stakeholder_matrix": stakeholder_matrix,
        "document_sections": document_sections,
        "control_tower": control_tower,
        "team_members": team_members or [],
        "assignment_recommendations": assignment_recommendations,
    }


def build_control_tower(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
    task_breakdown: list[dict[str, Any]],
    risk_matrix: dict[str, Any],
    scope_control: list[dict[str, Any]],
    traceability: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build deterministic EVM and Monte Carlo style PM control signals."""
    total_hours = sum(int(task.get("estimated_hours", 0) or 0) for task in task_breakdown)
    total_hours = max(total_hours, 1)
    requirement_count = max(len(requirements), 1)
    high_risk = sum(1 for audit in audits if audit.get("risk_level") == "高")
    medium_risk = sum(1 for audit in audits if audit.get("risk_level") == "中")
    severe_risk_items = [
        item for item in risk_matrix.get("items", [])
        if item.get("severity") in {"高", "中"}
    ]
    coverage = coverage_rate(traceability) * 100
    avg_quality = (
        sum(float(audit.get("audit_score", 0) or 0) for audit in audits) / len(audits)
        if audits else 0
    )

    planned_value = round(total_hours * 0.42, 1)
    earned_ratio = 0.34 + min(0.18, coverage / 500) + min(0.12, avg_quality / 900)
    earned_ratio -= min(0.16, (high_risk * 0.05 + len(scope_control) * 0.018))
    earned_ratio = max(0.20, min(0.72, earned_ratio))
    earned_value = round(total_hours * earned_ratio, 1)
    actual_cost = round(
        planned_value
        + high_risk * 8
        + medium_risk * 4
        + len(scope_control) * 2.5
        + len(severe_risk_items) * 1.5,
        1,
    )
    spi = round(earned_value / planned_value, 2) if planned_value else 1
    cpi = round(earned_value / actual_cost, 2) if actual_cost else 1

    risk_pressure = high_risk * 16 + medium_risk * 8 + len(scope_control) * 5
    uncertainty = min(0.45, 0.10 + risk_pressure / max(requirement_count * 180, 1))
    p50_hours = round(total_hours * (1 + uncertainty * 0.45))
    p80_hours = round(total_hours * (1 + uncertainty * 1.25))
    p95_hours = round(total_hours * (1 + uncertainty * 1.85))
    budget_hours = round(total_hours * 1.18)
    overrun_probability = round(max(4, min(92, (p80_hours - budget_hours) / max(budget_hours, 1) * 100 + risk_pressure * 0.7)))
    delay_probability = round(max(6, min(95, (1 - spi) * 75 + high_risk * 11 + len(scope_control) * 4)))
    confidence = round(max(5, min(96, 100 - overrun_probability * 0.45 - delay_probability * 0.35 - len(severe_risk_items) * 2)))

    if cpi < 0.85 or spi < 0.85 or overrun_probability >= 55:
        status = "红色预警"
        recommendation = "建议立即冻结高风险范围，召开变更控制会，优先补齐量化验收标准后再承诺排期。"
    elif cpi < 0.95 or spi < 0.95 or overrun_probability >= 35:
        status = "黄色关注"
        recommendation = "建议把待澄清需求前置到本周评审，并为高风险任务预留返工缓冲。"
    else:
        status = "绿色可控"
        recommendation = "当前基线基本可控，可以进入迭代计划，但仍需持续跟踪风险和范围变更。"

    drivers = []
    if high_risk:
        drivers.append(f"{high_risk} 条高风险需求拉低成本与进度置信度")
    if len(scope_control):
        drivers.append(f"{len(scope_control)} 个范围不清项可能造成返工")
    if coverage < 80:
        drivers.append("测试追溯覆盖不足，验收阶段缺陷外溢概率较高")
    if not drivers:
        drivers.append("当前主要风险来自常规开发不确定性和接口联调成本")

    return {
        "status": status,
        "baseline_hours": total_hours,
        "budget_hours": budget_hours,
        "planned_value": planned_value,
        "earned_value": earned_value,
        "actual_cost": actual_cost,
        "spi": spi,
        "cpi": cpi,
        "p50_hours": p50_hours,
        "p80_hours": p80_hours,
        "p95_hours": p95_hours,
        "overrun_probability": overrun_probability,
        "delay_probability": delay_probability,
        "confidence": confidence,
        "recommendation": recommendation,
        "drivers": drivers,
        "assumption": "以任务工时为成本单位，结合需求风险、范围不清和测试覆盖率进行确定性蒙特卡罗近似估算。",
    }


def build_pm_dashboard(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
    review_queue: list[dict[str, Any]],
    task_breakdown: list[dict[str, Any]],
    scope_control: list[dict[str, Any]],
    traceability: list[dict[str, Any]],
) -> dict[str, Any]:
    total = len(requirements)
    avg_quality = (
        sum(float(audit.get("audit_score", 0) or 0) for audit in audits) / len(audits)
        if audits
        else 0
    )
    coverage = coverage_rate(traceability) * 100
    high_risk = sum(1 for audit in audits if audit.get("risk_level") == "高")
    medium_risk = sum(1 for audit in audits if audit.get("risk_level") == "中")
    scope_count = len(scope_control)
    estimated_hours = sum(int(task.get("estimated_hours", 0) or 0) for task in task_breakdown)

    risk_penalty = high_risk * 9 + medium_risk * 4
    scope_penalty = scope_count * 3
    health_score = round(avg_quality * 0.52 + coverage * 0.28 + 20 - risk_penalty - scope_penalty)
    health_score = max(0, min(100, health_score))

    if health_score >= 85:
        health_label = "健康"
        next_action = "可以进入迭代计划，保留常规需求评审。"
    elif health_score >= 70:
        health_label = "需关注"
        next_action = "优先处理高风险需求和范围不清项，再进入排期。"
    else:
        health_label = "高风险"
        next_action = "建议召开需求澄清会，冻结核心范围后再估算工期。"

    return {
        "health_score": health_score,
        "health_label": health_label,
        "next_action": next_action,
        "requirements": total,
        "review_queue_count": len(review_queue),
        "high_risk_count": high_risk,
        "medium_risk_count": medium_risk,
        "unclear_scope_count": scope_count,
        "estimated_hours": estimated_hours,
        "coverage_rate": round(coverage),
        "average_quality": round(avg_quality, 1),
    }


def build_review_queue(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    audit_by_req = {str(audit.get("req_id", "")): audit for audit in audits}
    queue: list[dict[str, Any]] = []
    for req in requirements:
        req_id = str(req.get("req_id", ""))
        audit = audit_by_req.get(req_id, {})
        issues = normalized_issues(audit)
        vague_hits = hit_words(str(req.get("content", "")), VAGUE_WORDS)
        risk = str(audit.get("risk_level", "低"))
        needs_review = bool(issues or vague_hits or risk in {"高", "中"})
        if not needs_review:
            continue

        priority = "P0" if risk == "高" else "P1" if risk == "中" else "P2"
        owner_role = infer_owner_role(req)
        issue_type = "范围/验收不清" if vague_hits else "质量审计问题"
        if contains_any(req, SECURITY_TERMS):
            issue_type = "权限与安全边界"
        elif contains_any(req, API_TERMS):
            issue_type = "接口与一致性风险"
        elif contains_any(req, DATA_TERMS):
            issue_type = "数据口径风险"

        queue.append(
            {
                "req_id": req_id,
                "module": req.get("module", ""),
                "content": req.get("content", ""),
                "risk_level": risk,
                "priority": priority,
                "issue_type": issue_type,
                "reason": "；".join(issues[:2] or [f"存在模糊词：{', '.join(vague_hits)}"]),
                "suggested_action": audit.get("suggestion")
                or "补充量化指标、异常场景和验收标准。",
                "owner_role": owner_role,
            }
        )
    return sorted(queue, key=lambda item: {"P0": 0, "P1": 1, "P2": 2}.get(item["priority"], 3))


def build_task_breakdown(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    audit_by_req = {str(audit.get("req_id", "")): audit for audit in audits}
    tasks: list[dict[str, Any]] = []

    for req in requirements:
        req_id = str(req.get("req_id", ""))
        audit = audit_by_req.get(req_id, {})
        risk = str(audit.get("risk_level", "低"))
        content = str(req.get("content", ""))
        module = str(req.get("module", "通用模块"))
        risk_extra = 4 if risk == "高" else 2 if risk == "中" else 0
        priority = "高" if risk == "高" else "中" if risk == "中" else str(req.get("priority", "中"))

        tasks.append(task(req_id, module, "产品经理", f"澄清 {req_id} 的验收口径与范围边界", 2 + risk_extra, priority, "需求评审"))

        if not contains_any(req, ["NFR", "非功能"]):
            tasks.append(task(req_id, module, "前端工程师", f"实现 {module} 的页面交互与状态反馈", 5 + risk_extra, priority, "原型/接口字段确认"))

        backend_hours = 6 + risk_extra
        if contains_any(req, API_TERMS + SECURITY_TERMS + DATA_TERMS):
            backend_hours += 3
        tasks.append(task(req_id, module, "后端工程师", f"实现 {module} 的业务规则、接口与数据校验", backend_hours, priority, "需求冻结"))

        test_hours = 4 + risk_extra
        if any(word in content for word in ["异常", "边界", "失败", "超时", "重复"]):
            test_hours += 2
        tasks.append(task(req_id, module, "测试工程师", f"设计并执行 {req_id} 的正向、异常和边界测试", test_hours, priority, "验收标准"))

        if contains_any(req, API_TERMS + DATA_TERMS + SECURITY_TERMS) or req_id.startswith(("API", "NFR")):
            tasks.append(task(req_id, module, "技术负责人", f"补充 {req_id} 的接口、数据口径或安全设计说明", 3 + risk_extra, priority, "架构评审"))

    return tasks


def build_risk_matrix(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
    contexts_by_req: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    audit_by_req = {str(audit.get("req_id", "")): audit for audit in audits}
    cells = [
        {"probability": p, "impact": i, "items": []}
        for p in ["低", "中", "高"]
        for i in ["低", "中", "高"]
    ]
    cell_map = {(cell["probability"], cell["impact"]): cell for cell in cells}
    risk_items: list[dict[str, Any]] = []

    for req in requirements:
        req_id = str(req.get("req_id", ""))
        audit = audit_by_req.get(req_id, {})
        issues = normalized_issues(audit)
        vague_hits = hit_words(str(req.get("content", "")), VAGUE_WORDS)
        evidence_count = len(contexts_by_req.get(req_id, []))
        probability_score = len(issues) + len(vague_hits)
        if evidence_count < 2:
            probability_score += 1
        probability = level_from_score(probability_score, medium_at=2, high_at=4)

        impact_score = 1
        if contains_any(req, SECURITY_TERMS):
            impact_score += 3
        if contains_any(req, API_TERMS):
            impact_score += 2
        if contains_any(req, DATA_TERMS):
            impact_score += 2
        if req_id.startswith("NFR"):
            impact_score += 2
        impact = level_from_score(impact_score, medium_at=3, high_at=5)
        severity = risk_severity(probability, impact)

        item = {
            "req_id": req_id,
            "module": req.get("module", ""),
            "title": short_text(str(req.get("content", "")), 42),
            "probability": probability,
            "impact": impact,
            "severity": severity,
            "reason": risk_reason(req, issues, vague_hits),
            "mitigation": mitigation_for(req),
            "owner_role": infer_owner_role(req),
        }
        risk_items.append(item)
        cell_map[(probability, impact)]["items"].append(item)

    return {
        "cells": cells,
        "items": sorted(risk_items, key=lambda item: risk_rank(item), reverse=True),
    }


def build_clarification_questions(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    audit_by_req = {str(audit.get("req_id", "")): audit for audit in audits}
    questions: list[dict[str, Any]] = []

    for req in requirements:
        req_id = str(req.get("req_id", ""))
        content = str(req.get("content", ""))
        audit = audit_by_req.get(req_id, {})
        risk = str(audit.get("risk_level", "低"))
        vague_hits = hit_words(content, VAGUE_WORDS)

        if vague_hits:
            questions.append(
                question(
                    req,
                    f"{', '.join(vague_hits[:3])} 这些描述需要量化到什么指标？",
                    "模糊词会影响验收标准、工期估算和测试覆盖。",
                    "产品经理、业务负责人、测试工程师",
                    risk,
                )
            )
        if contains_any(req, SECURITY_TERMS):
            questions.append(
                question(
                    req,
                    "不同角色的数据权限边界、审计日志和异常处理规则分别是什么？",
                    "权限边界不清会造成越权访问和返工。",
                    "产品经理、架构师、后端工程师、测试工程师",
                    risk,
                )
            )
        if contains_any(req, API_TERMS):
            questions.append(
                question(
                    req,
                    "接口在超时、重复提交、重试和并发情况下如何保证幂等与一致性？",
                    "接口规则会影响后端设计、自动化测试和上线风险。",
                    "后端工程师、测试工程师、产品经理",
                    risk,
                )
            )
        if contains_any(req, DATA_TERMS):
            questions.append(
                question(
                    req,
                    "统计指标的数据来源、刷新频率、筛选口径和导出字段是否已确认？",
                    "数据口径不一致会导致报表可信度下降。",
                    "产品经理、数据负责人、测试工程师",
                    risk,
                )
            )
        if "未体现异常" in "；".join(normalized_issues(audit)):
            questions.append(
                question(
                    req,
                    "该需求的失败、空数据、权限不足、超时和边界场景分别如何处理？",
                    "异常路径缺失会降低测试覆盖并推高上线风险。",
                    "产品经理、测试工程师",
                    risk,
                )
            )

    unique: dict[tuple[str, str], dict[str, Any]] = {}
    for item in questions:
        unique[(item["req_id"], item["question"])] = item
    return list(unique.values())[:24]


def build_scope_control(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    audit_by_req = {str(audit.get("req_id", "")): audit for audit in audits}
    controls: list[dict[str, Any]] = []

    for req in requirements:
        content = str(req.get("content", ""))
        audit = audit_by_req.get(str(req.get("req_id", "")), {})
        vague_hits = hit_words(content, VAGUE_WORDS)
        broad_hits = hit_words(content, SCOPE_TERMS)
        issues = normalized_issues(audit)

        if not vague_hits and not broad_hits and not issues:
            continue

        current_phrase = ", ".join((vague_hits or broad_hits)[:4]) or short_text(content, 36)
        problem = "范围边界未量化" if vague_hits or broad_hits else "验收条件不足"
        controls.append(
            {
                "req_id": req.get("req_id", ""),
                "module": req.get("module", ""),
                "current_phrase": current_phrase,
                "problem": problem,
                "impact": "影响工期估算、验收口径和测试用例完整性。",
                "proposed_quantification": propose_quantification(content, current_phrase),
                "owner_role": "产品经理",
            }
        )

    return controls


def build_wbs_plan(task_breakdown: list[dict[str, Any]]) -> list[dict[str, Any]]:
    phases = [
        {
            "phase_id": "WBS-1",
            "phase": "需求澄清与范围冻结",
            "roles": ["产品经理"],
            "deliverable": "范围说明书、需求评审结论、澄清问题清单",
        },
        {
            "phase_id": "WBS-2",
            "phase": "架构与接口设计",
            "roles": ["技术负责人", "后端工程师"],
            "deliverable": "接口设计、权限矩阵、数据口径说明",
        },
        {
            "phase_id": "WBS-3",
            "phase": "前后端功能实现",
            "roles": ["前端工程师", "后端工程师"],
            "deliverable": "可运行功能模块、接口联调结果",
        },
        {
            "phase_id": "WBS-4",
            "phase": "测试验证与质量保证",
            "roles": ["测试工程师"],
            "deliverable": "验收标准、测试用例、缺陷记录",
        },
        {
            "phase_id": "WBS-5",
            "phase": "验收交付与项目文档",
            "roles": ["产品经理", "技术负责人"],
            "deliverable": "演示 Demo、项目管理报告、升级说明",
        },
    ]
    rows: list[dict[str, Any]] = []
    total_hours = 0
    for phase in phases:
        phase_tasks = [
            item
            for item in task_breakdown
            if item.get("owner_role") in phase["roles"]
            or (phase["phase_id"] == "WBS-5" and item.get("owner_role") in {"产品经理", "技术负责人"})
        ]
        hours = sum(int(item.get("estimated_hours", 0) or 0) for item in phase_tasks)
        if phase["phase_id"] == "WBS-5":
            hours = max(12, round(hours * 0.2))
        total_hours += hours
        rows.append(
            {
                **phase,
                "task_count": len(phase_tasks),
                "estimated_hours": hours,
                "owner": "、".join(phase["roles"]),
                "completion": 0,
            }
        )
    if rows and total_hours:
        for row in rows:
            row["workload_ratio"] = round(row["estimated_hours"] / total_hours * 100)
    return rows


def build_gantt_plan(wbs_plan: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cursor = 1
    plan: list[dict[str, Any]] = []
    for item in wbs_plan:
        duration = max(1, round(int(item.get("estimated_hours", 0) or 0) / 18))
        if item["phase_id"] == "WBS-1":
            duration = max(duration, 1)
        if item["phase_id"] == "WBS-3":
            duration = max(duration, 3)
        start = cursor
        end = start + duration - 1
        plan.append(
            {
                "phase_id": item["phase_id"],
                "phase": item["phase"],
                "start_week": start,
                "end_week": end,
                "duration_weeks": duration,
                "owner": item["owner"],
                "deliverable": item["deliverable"],
            }
        )
        cursor = end if item["phase_id"] in {"WBS-2", "WBS-3"} else end + 1
    return plan


def build_change_impact(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
    task_breakdown: list[dict[str, Any]],
    acceptance_criteria: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    risk_matrix: dict[str, Any],
) -> list[dict[str, Any]]:
    audit_by_req = {str(audit.get("req_id", "")): audit for audit in audits}
    risk_by_req = {str(item.get("req_id", "")): item for item in risk_matrix.get("items", [])}
    rows: list[dict[str, Any]] = []
    for req in requirements:
        req_id = str(req.get("req_id", ""))
        audit = audit_by_req.get(req_id, {})
        tasks = [task for task in task_breakdown if task.get("req_id") == req_id]
        ac_count = sum(1 for item in acceptance_criteria if item.get("req_id") == req_id)
        case_count = sum(1 for item in test_cases if item.get("req_id") == req_id)
        risk = risk_by_req.get(req_id, {})
        base_hours = sum(int(task.get("estimated_hours", 0) or 0) for task in tasks)
        multiplier = 0.28 if audit.get("risk_level") == "高" else 0.18 if audit.get("risk_level") == "中" else 0.12
        extra_hours = max(2, round(base_hours * multiplier))
        impacted = ["任务计划", "验收标准", "测试用例"]
        if contains_any(req, API_TERMS):
            impacted.append("接口设计")
        if contains_any(req, DATA_TERMS):
            impacted.append("数据口径")
        if contains_any(req, SECURITY_TERMS):
            impacted.append("权限与安全")
        rows.append(
            {
                "req_id": req_id,
                "module": req.get("module", ""),
                "change_type": "需求澄清/范围调整",
                "impact_level": risk.get("severity", audit.get("risk_level", "低")),
                "impacted_objects": "、".join(impacted),
                "affected_tasks": len(tasks),
                "affected_acceptance_criteria": ac_count,
                "affected_test_cases": case_count,
                "estimated_rework_hours": extra_hours,
                "control_action": "提交变更申请，评估工期与测试回归范围后再进入排期。",
            }
        )
    return sorted(rows, key=lambda item: item["estimated_rework_hours"], reverse=True)


def build_stakeholder_matrix(
    requirements: list[dict[str, Any]],
    task_breakdown: list[dict[str, Any]],
    clarification_questions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    role_hours: dict[str, int] = {}
    for task_item in task_breakdown:
        role = str(task_item.get("owner_role", "项目成员"))
        role_hours[role] = role_hours.get(role, 0) + int(task_item.get("estimated_hours", 0) or 0)

    base = [
        ("项目经理", "总体进度、范围、成本、风险", "每日站会 + 周例会", "项目计划、风险清单、变更记录", "高"),
        ("产品经理", "需求范围、验收口径、用户价值", "需求评审会", "评审队列、澄清问题、范围控制项", "高"),
        ("技术负责人", "架构方案、接口一致性、技术风险", "技术评审会", "风险矩阵、接口设计、技术升级说明", "高"),
        ("前端工程师", "页面交互、联调节奏、异常反馈", "迭代看板", "前端任务、接口字段、验收标准", "中"),
        ("后端工程师", "接口实现、数据一致性、权限控制", "迭代看板", "后端任务、接口规则、数据口径", "高"),
        ("测试工程师", "测试覆盖、缺陷趋势、回归范围", "测试评审会", "验收标准、测试用例、追溯矩阵", "高"),
        ("业务负责人", "业务规则、验收结论、上线价值", "里程碑评审", "范围说明、演示 Demo、验收报告", "高"),
    ]
    question_count = len(clarification_questions)
    requirement_count = len(requirements)
    rows = []
    for role, expectation, cadence, artifact, influence in base:
        rows.append(
            {
                "stakeholder": role,
                "expectation": expectation,
                "communication_cadence": cadence,
                "communication_artifact": artifact,
                "influence": influence,
                "workload_hours": role_hours.get(role, 0),
                "attention": "需求待澄清较多" if role in {"项目经理", "产品经理"} and question_count > requirement_count else "常规跟踪",
            }
        )
    return rows


def build_document_sections(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
    task_breakdown: list[dict[str, Any]],
    risk_matrix: dict[str, Any],
    stakeholder_matrix: list[dict[str, Any]],
    scope_control: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    high_risks = [item for item in risk_matrix.get("items", []) if item.get("severity") == "高"]
    total_hours = sum(int(task.get("estimated_hours", 0) or 0) for task in task_breakdown)
    return [
        {
            "section": "项目背景与目标",
            "content": f"平台面向软件需求分析与项目管理场景，自动处理 {len(requirements)} 条核心需求，目标是降低需求评审、测试设计和项目计划编制成本。",
        },
        {
            "section": "范围定义",
            "content": f"系统范围覆盖 PRD 导入、需求抽取、知识库证据检索、验收标准生成、测试用例生成和 PM 决策分析；当前识别 {len(scope_control)} 个范围不清项。",
        },
        {
            "section": "进度规划",
            "content": f"系统根据角色任务拆解估算总工作量约 {total_hours} 小时，并形成 WBS 与甘特图初稿。",
        },
        {
            "section": "质量保证",
            "content": f"质量管理采用规则审计、知识库证据约束、验收标准、测试用例和追溯矩阵联动，避免需求到测试的断链。",
        },
        {
            "section": "干系人管理",
            "content": f"系统生成 {len(stakeholder_matrix)} 类干系人沟通策略，明确关注点、沟通频率和交付物。",
        },
        {
            "section": "风险管理",
            "content": f"系统基于概率与影响度构建风险矩阵，当前识别高风险项 {len(high_risks)} 个，并给出缓解措施。",
        },
        {
            "section": "智能项目管理应用",
            "content": "本项目将知识库证据、需求质量规则、智能生成和项目管理知识结合，用于需求评审、测试资产生成、计划估算、变更影响分析和项目文档生成。",
        },
    ]


def task(req_id: str, module: str, owner: str, title: str, hours: int, priority: str, dependency: str) -> dict[str, Any]:
    role_code = {
        "产品经理": "PM",
        "前端工程师": "FE",
        "后端工程师": "BE",
        "测试工程师": "QA",
        "技术负责人": "TL",
    }.get(owner, "TASK")
    return {
        "task_id": f"{role_code}-{req_id}",
        "req_id": req_id,
        "module": module,
        "owner_role": owner,
        "title": title,
        "estimated_hours": int(hours),
        "priority": priority,
        "dependency": dependency,
        "status": "待排期",
    }


def question(req: dict[str, Any], text: str, reason: str, participants: str, risk: str) -> dict[str, Any]:
    return {
        "req_id": req.get("req_id", ""),
        "module": req.get("module", ""),
        "question": text,
        "reason": reason,
        "participants": participants,
        "priority": "高" if risk == "高" else "中",
    }


def normalized_issues(audit: dict[str, Any]) -> list[str]:
    issues = [str(item) for item in audit.get("issues", []) if str(item).strip()]
    return [item for item in issues if item != "未发现明显问题"]


def hit_words(text: str, words: list[str]) -> list[str]:
    return [word for word in words if word and word in text]


def contains_any(req: dict[str, Any], words: list[str]) -> bool:
    haystack = " ".join(
        [
            str(req.get("req_id", "")),
            str(req.get("module", "")),
            str(req.get("actor", "")),
            str(req.get("content", "")),
        ]
    ).lower()
    return any(word.lower() in haystack for word in words)


def infer_owner_role(req: dict[str, Any]) -> str:
    if contains_any(req, SECURITY_TERMS):
        return "架构师/后端工程师"
    if contains_any(req, API_TERMS):
        return "后端工程师"
    if contains_any(req, DATA_TERMS):
        return "产品经理/数据负责人"
    if str(req.get("req_id", "")).startswith("NFR"):
        return "技术负责人"
    return "产品经理"


def level_from_score(score: int, medium_at: int, high_at: int) -> str:
    if score >= high_at:
        return "高"
    if score >= medium_at:
        return "中"
    return "低"


def risk_severity(probability: str, impact: str) -> str:
    rank = {"低": 1, "中": 2, "高": 3}
    value = rank.get(probability, 1) * rank.get(impact, 1)
    if value >= 6:
        return "高"
    if value >= 3:
        return "中"
    return "低"


def risk_rank(item: dict[str, Any]) -> int:
    rank = {"低": 1, "中": 2, "高": 3}
    return rank.get(item.get("probability"), 1) * 10 + rank.get(item.get("impact"), 1)


def risk_reason(req: dict[str, Any], issues: list[str], vague_hits: list[str]) -> str:
    parts = []
    if issues:
        parts.append("审计问题：" + "；".join(issues[:2]))
    if vague_hits:
        parts.append("模糊词：" + "、".join(vague_hits[:4]))
    if contains_any(req, SECURITY_TERMS):
        parts.append("涉及权限/安全边界")
    if contains_any(req, API_TERMS):
        parts.append("涉及接口幂等或一致性")
    if contains_any(req, DATA_TERMS):
        parts.append("涉及数据口径")
    return "；".join(parts) or "需求依赖较少，按常规风险跟踪。"


def mitigation_for(req: dict[str, Any]) -> str:
    if contains_any(req, SECURITY_TERMS):
        return "补充权限矩阵、审计日志和越权测试。"
    if contains_any(req, API_TERMS):
        return "明确幂等键、重试策略、错误码和并发处理规则。"
    if contains_any(req, DATA_TERMS):
        return "冻结指标口径、数据来源和导出字段。"
    if contains_any(req, REALTIME_TERMS):
        return "量化刷新频率、延迟阈值和失败提醒策略。"
    return "补充量化验收标准和异常场景。"


def propose_quantification(content: str, phrase: str) -> str:
    if any(word in content for word in ["快速", "响应", "查询", "首页"]):
        return "改为：95% 请求响应时间不超过 2 秒，并定义统计口径。"
    if any(word in content for word in ["稳定", "可靠", "良好"]):
        return "改为：月可用性不低于 99.5%，关键操作失败率不超过 0.5%。"
    if any(word in content for word in ["实时", "及时", "提醒", "通知"]):
        return "改为：状态变化后 30 秒内完成通知，失败后支持重试和记录原因。"
    if any(word in content for word in ["大量", "并发"]):
        return "改为：明确并发用户数、QPS、数据量和性能阈值。"
    if any(word in content for word in ["友好", "美观", "方便", "简单"]):
        return "改为：定义页面字段、错误提示、操作步数和可用性验收标准。"
    return f"将“{phrase}”改写为可度量的时间、数量、成功率或边界条件。"


def short_text(text: str, limit: int) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1] + "…"
