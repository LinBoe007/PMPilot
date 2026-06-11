from typing import Any


def build_traceability_matrix(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
    acceptance_criteria: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    contexts_by_req: dict[str, list[dict[str, str]]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    audit_by_req = {str(item.get("req_id", "")): item for item in audits}

    for req in requirements:
        req_id = str(req.get("req_id", ""))
        req_acs = [item for item in acceptance_criteria if item.get("req_id") == req_id]
        req_cases = [item for item in test_cases if item.get("req_id") == req_id]
        audit = audit_by_req.get(req_id, {})
        contexts = contexts_by_req.get(req_id, [])

        rows.append(
            {
                "需求编号": req_id,
                "模块": req.get("module", ""),
                "需求描述": req.get("content", ""),
                "审计方式": audit.get("audit_method", "本地规则审计"),
                "质量评分": audit.get("audit_score", ""),
                "风险等级": audit.get("risk_level", ""),
                "主要问题": "；".join(audit.get("issues", [])),
                "RAG证据ID": "、".join(
                    context.get("evidence_id", "") for context in contexts[:3]
                ),
                "RAG引用来源": "；".join(
                    f"{context.get('evidence_id', '')}:{context.get('category', '')}/{context.get('title', '')}"
                    for context in contexts[:3]
                ),
                "验收标准ID": "、".join(str(item.get("ac_id", "")) for item in req_acs),
                "测试用例ID": "、".join(str(item.get("case_id", "")) for item in req_cases),
                "覆盖状态": "已覆盖" if req_acs and req_cases else "待补充",
            }
        )

    return rows


def coverage_rate(traceability_rows: list[dict[str, Any]]) -> float:
    if not traceability_rows:
        return 0.0
    covered = sum(1 for row in traceability_rows if row.get("覆盖状态") == "已覆盖")
    return covered / len(traceability_rows)
