from io import BytesIO
from typing import Any

import pandas as pd


def to_excel_bytes(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
    acceptance_criteria: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    traceability: list[dict[str, Any]] | None = None,
    rag_evidence: list[dict[str, Any]] | None = None,
    pm_analysis: dict[str, Any] | None = None,
    historical_evidence: list[dict[str, Any]] | None = None,
) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        pd.DataFrame(requirements).to_excel(writer, index=False, sheet_name="需求列表")
        pd.DataFrame(audits).to_excel(writer, index=False, sheet_name="需求审计")
        if rag_evidence:
            pd.DataFrame(rag_evidence).to_excel(writer, index=False, sheet_name="RAG检索证据")
        if historical_evidence:
            pd.DataFrame(historical_evidence).to_excel(writer, index=False, sheet_name="历史案例")
        pd.DataFrame(acceptance_criteria).to_excel(writer, index=False, sheet_name="验收标准")
        pd.DataFrame(test_cases).to_excel(writer, index=False, sheet_name="测试用例")
        if traceability:
            pd.DataFrame(traceability).to_excel(writer, index=False, sheet_name="追溯矩阵")
        if pm_analysis:
            pd.DataFrame([pm_analysis.get("pm_dashboard", {})]).to_excel(
                writer, index=False, sheet_name="PM驾驶舱"
            )
            pd.DataFrame(pm_analysis.get("review_queue", [])).to_excel(
                writer, index=False, sheet_name="评审队列"
            )
            pd.DataFrame(pm_analysis.get("task_breakdown", [])).to_excel(
                writer, index=False, sheet_name="任务拆解"
            )
            pd.DataFrame(pm_analysis.get("risk_matrix", {}).get("items", [])).to_excel(
                writer, index=False, sheet_name="风险清单"
            )
            pd.DataFrame([pm_analysis.get("control_tower", {})]).to_excel(
                writer, index=False, sheet_name="EVM预算预警"
            )
            pd.DataFrame(pm_analysis.get("team_members", [])).to_excel(
                writer, index=False, sheet_name="成员档案"
            )
            assignments = pm_analysis.get("assignment_recommendations", {})
            pd.DataFrame(assignments.get("recommendations", [])).to_excel(
                writer, index=False, sheet_name="AI派工建议"
            )
            confirmed_rows = []
            for item in assignments.get("recommendations", []):
                pm_assignment = item.get("pm_assignment", {}) or {}
                confirmed_rows.append(
                    {
                        "task_id": item.get("task_id", ""),
                        "task": item.get("title", ""),
                        "ai_owner": item.get("recommended_owner", ""),
                        "pm_owner": pm_assignment.get("name") or pm_assignment.get("owner_name") or item.get("recommended_owner", ""),
                        "pm_hours": pm_assignment.get("estimated_hours") or item.get("estimated_hours", 0),
                        "status": pm_assignment.get("status", "ai_recommended"),
                        "note": pm_assignment.get("note", ""),
                    }
                )
            pd.DataFrame(confirmed_rows).to_excel(
                writer, index=False, sheet_name="PM确认派工"
            )
            pd.DataFrame(assignments.get("team_load", [])).to_excel(
                writer, index=False, sheet_name="团队负载"
            )
    return output.getvalue()


def to_markdown_report(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
    acceptance_criteria: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    traceability: list[dict[str, Any]] | None = None,
    rag_evidence: list[dict[str, Any]] | None = None,
    pm_analysis: dict[str, Any] | None = None,
) -> str:
    parts = ["# RA-RAG 需求分析报告\n"]
    parts.append("## 需求列表\n")
    parts.append(pd.DataFrame(requirements).to_markdown(index=False))
    parts.append("\n\n## 需求质量审计\n")
    parts.append(pd.DataFrame(audits).to_markdown(index=False))
    if rag_evidence:
        parts.append("\n\n## RAG 检索证据\n")
        parts.append(pd.DataFrame(rag_evidence).to_markdown(index=False))
    parts.append("\n\n## Given-When-Then 验收标准\n")
    parts.append(pd.DataFrame(acceptance_criteria).to_markdown(index=False))
    parts.append("\n\n## 测试用例\n")
    parts.append(pd.DataFrame(test_cases).to_markdown(index=False))
    if traceability:
        parts.append("\n\n## 需求-验收标准-测试用例追溯矩阵\n")
        parts.append(pd.DataFrame(traceability).to_markdown(index=False))
    if pm_analysis:
        dashboard = pm_analysis.get("pm_dashboard", {})
        parts.append("\n\n## AI 项目管理分析\n")
        parts.append(pd.DataFrame([dashboard]).to_markdown(index=False))
        parts.append("\n\n### 需求评审队列\n")
        parts.append(pd.DataFrame(pm_analysis.get("review_queue", [])).to_markdown(index=False))
        parts.append("\n\n### AI 任务拆解\n")
        parts.append(pd.DataFrame(pm_analysis.get("task_breakdown", [])).to_markdown(index=False))
        parts.append("\n\n### 风险矩阵清单\n")
        risk_items = pm_analysis.get("risk_matrix", {}).get("items", [])
        parts.append(pd.DataFrame(risk_items).to_markdown(index=False))
        parts.append("\n\n### 沟通澄清问题\n")
        parts.append(pd.DataFrame(pm_analysis.get("clarification_questions", [])).to_markdown(index=False))
        parts.append("\n\n### 范围控制建议\n")
        parts.append(pd.DataFrame(pm_analysis.get("scope_control", [])).to_markdown(index=False))
        parts.append("\n\n### WBS 工作分解结构\n")
        parts.append(pd.DataFrame(pm_analysis.get("wbs_plan", [])).to_markdown(index=False))
        parts.append("\n\n### 甘特图进度计划\n")
        parts.append(pd.DataFrame(pm_analysis.get("gantt_plan", [])).to_markdown(index=False))
        parts.append("\n\n### 需求变更影响分析\n")
        parts.append(pd.DataFrame(pm_analysis.get("change_impact", [])).to_markdown(index=False))
        parts.append("\n\n### 干系人沟通矩阵\n")
        parts.append(pd.DataFrame(pm_analysis.get("stakeholder_matrix", [])).to_markdown(index=False))
        parts.append("\n\n### 项目管理文档章节草稿\n")
        parts.append(pd.DataFrame(pm_analysis.get("document_sections", [])).to_markdown(index=False))
        control_tower = pm_analysis.get("control_tower", {})
        if control_tower:
            parts.append("\n\n### EVM / Monte Carlo 项目预算与工期预警\n")
            parts.append(pd.DataFrame([control_tower]).to_markdown(index=False))
        if pm_analysis.get("team_members"):
            parts.append("\n\n### 团队成员能力画像\n")
            parts.append(pd.DataFrame(pm_analysis.get("team_members", [])).to_markdown(index=False))
        assignments = pm_analysis.get("assignment_recommendations", {})
        if assignments.get("recommendations"):
            parts.append("\n\n### AI 派工建议与 PM 确认记录\n")
            rows = []
            for item in assignments.get("recommendations", []):
                pm_assignment = item.get("pm_assignment", {}) or {}
                rows.append(
                    {
                        "task_id": item.get("task_id", ""),
                        "task": item.get("title", ""),
                        "ai_owner": item.get("recommended_owner", ""),
                        "score": item.get("recommendation_score", 0),
                        "pm_owner": pm_assignment.get("name") or pm_assignment.get("owner_name") or item.get("recommended_owner", ""),
                        "pm_hours": pm_assignment.get("estimated_hours") or item.get("estimated_hours", 0),
                        "status": pm_assignment.get("status", "ai_recommended"),
                        "note": pm_assignment.get("note", ""),
                    }
                )
            parts.append(pd.DataFrame(rows).to_markdown(index=False))
    return "\n".join(parts)
