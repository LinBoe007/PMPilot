from typing import Any

from .json_utils import extract_json
from .llm_client import QwenLLM


SYSTEM_PROMPT = "你是资深测试工程师，擅长根据验收标准生成清晰可执行的测试用例。"


def generate_test_cases_batch(
    requirements: list[dict[str, Any]],
    acceptance_criteria: list[dict[str, str]],
    contexts_by_req: dict[str, list[dict[str, str]]],
    llm: QwenLLM | None = None,
) -> list[dict[str, str]]:
    if not llm:
        results: list[dict[str, str]] = []
        for req in requirements:
            req_id = str(req.get("req_id", ""))
            req_acs = [ac for ac in acceptance_criteria if ac.get("req_id") == req_id]
            results.extend(fallback_test_cases(req, req_acs))
        return results

    compact_items = []
    for req in requirements:
        req_id = str(req.get("req_id", ""))
        compact_items.append(
            {
                "requirement": req,
                "acceptance_criteria": [
                    ac for ac in acceptance_criteria if ac.get("req_id") == req_id
                ],
                "rag_evidence": [
                    {
                        "evidence_id": context.get("evidence_id", ""),
                        "category": context.get("category", ""),
                        "title": context.get("title", ""),
                        "score": context.get("score", ""),
                        "match_reason": context.get("match_reason", ""),
                        "excerpt": context.get("excerpt", ""),
                    }
                    for context in contexts_by_req.get(req_id, [])[:3]
                ],
            }
        )

    prompt = f"""
请根据以下多条需求、验收标准和 RA-RAG 检索证据，批量生成测试用例。

重要要求：
1. 每条验收标准至少生成 1 条测试用例。
2. 测试步骤要清楚，可以人工执行。
3. 覆盖正常、异常或边界场景。
4. 每条测试用例必须填写 source_ac_id，说明来自哪条验收标准。
5. 每条测试用例必须填写 evidence_ids，引用使用到的 RAG 证据 ID。
6. 只输出 JSON 数组，不要输出解释。

JSON 字段：
- case_id
- req_id
- source_ac_id
- title
- precondition
- steps
- expected_result
- priority
- test_type
- evidence_ids

输入：
{compact_items}
"""
    data = extract_json(llm.chat(SYSTEM_PROMPT, prompt), default=[])
    if isinstance(data, list) and data:
        req_by_id = {str(req.get("req_id", "")): req for req in requirements}
        return [
            normalize_case(item, req_by_id.get(str(item.get("req_id", "")), requirements[0]), index)
            for index, item in enumerate(data, 1)
            if isinstance(item, dict)
        ]

    results: list[dict[str, str]] = []
    for req in requirements:
        req_id = str(req.get("req_id", ""))
        req_acs = [ac for ac in acceptance_criteria if ac.get("req_id") == req_id]
        results.extend(fallback_test_cases(req, req_acs))
    return results


def fallback_test_cases(
    requirement: dict[str, Any],
    acceptance_criteria: list[dict[str, str]],
) -> list[dict[str, str]]:
    req_id = str(requirement.get("req_id", "REQ-001"))
    cases = []
    for index, ac in enumerate(acceptance_criteria, 1):
        evidence_ids = str(ac.get("evidence_ids", ""))
        cases.append(
            {
                "case_id": f"TC-{req_id}-{index:02d}",
                "req_id": req_id,
                "source_ac_id": ac.get("ac_id", ""),
                "title": f"验证{requirement.get('module', '功能')} - {ac.get('type', '场景')}",
                "precondition": ac.get("given", ""),
                "steps": f"1. 准备测试数据\n2. 执行动作：{ac.get('when', '')}\n3. 观察系统反馈",
                "expected_result": ac.get("then", ""),
                "priority": requirement.get("priority", "中"),
                "test_type": ac.get("type", "功能测试"),
                "evidence_ids": evidence_ids,
            }
        )
    return cases


def normalize_case(item: Any, requirement: dict[str, Any], index: int) -> dict[str, str]:
    if not isinstance(item, dict):
        item = {}
    req_id = str(item.get("req_id") or requirement.get("req_id") or "REQ-001")
    evidence_ids = item.get("evidence_ids", "")
    if isinstance(evidence_ids, list):
        evidence_ids = "、".join(str(evidence_id) for evidence_id in evidence_ids if evidence_id)
    return {
        "case_id": str(item.get("case_id") or f"TC-{req_id}-{index:02d}"),
        "req_id": req_id,
        "source_ac_id": str(item.get("source_ac_id") or ""),
        "title": str(item.get("title") or "未命名测试用例"),
        "precondition": str(item.get("precondition") or ""),
        "steps": str(item.get("steps") or ""),
        "expected_result": str(item.get("expected_result") or ""),
        "priority": str(item.get("priority") or requirement.get("priority") or "中"),
        "test_type": str(item.get("test_type") or "功能测试"),
        "evidence_ids": str(evidence_ids or ""),
    }
