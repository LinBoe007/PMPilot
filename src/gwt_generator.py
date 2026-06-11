from typing import Any

from .json_utils import extract_json
from .llm_client import QwenLLM


SYSTEM_PROMPT = "你是资深测试分析师，擅长把软件需求转化为可测试的 Given-When-Then 验收标准。"


def generate_gwt_batch(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
    contexts_by_req: dict[str, list[dict[str, str]]],
    llm: QwenLLM | None = None,
) -> list[dict[str, str]]:
    if not llm:
        results: list[dict[str, str]] = []
        for req in requirements:
            req_id = str(req.get("req_id", ""))
            results.extend(fallback_gwt(req, contexts_by_req.get(req_id, [])))
        return results

    compact_items = []
    for req in requirements:
        req_id = str(req.get("req_id", ""))
        audit = next((item for item in audits if item.get("req_id") == req_id), {})
        contexts = contexts_by_req.get(req_id, [])
        compact_items.append(
            {
                "requirement": req,
                "audit": audit,
                "rag_evidence": [
                    {
                        "evidence_id": context.get("evidence_id", ""),
                        "category": context.get("category", ""),
                        "title": context.get("title", ""),
                        "score": context.get("score", ""),
                        "match_reason": context.get("match_reason", ""),
                        "excerpt": context.get("excerpt", ""),
                    }
                    for context in contexts[:4]
                ],
            }
        )

    prompt = f"""
请根据以下多条需求、质量审计结果和 RA-RAG 检索证据，批量生成 Given-When-Then 验收标准。

重要要求：
1. 每条需求生成 2 条验收标准，覆盖正常场景和异常/边界场景。
2. 每条验收标准必须可测试。
3. 生成内容必须参考 rag_evidence，不要凭空编造业务规则。
4. 每条验收标准必须填写 evidence_ids，引用你使用到的证据 ID。
5. 不确定的信息写成“需确认”。
6. 只输出 JSON 数组，不要输出解释。

JSON 字段：
- ac_id
- req_id
- type
- given
- when
- then
- evidence_ids

输入：
{compact_items}
"""
    data = extract_json(llm.chat(SYSTEM_PROMPT, prompt), default=[])
    if isinstance(data, list) and data:
        req_by_id = {str(req.get("req_id", "")): req for req in requirements}
        context_ids = {
            str(req.get("req_id", "")): [
                context.get("evidence_id", "")
                for context in contexts_by_req.get(str(req.get("req_id", "")), [])[:2]
            ]
            for req in requirements
        }
        return [
            normalize_ac(
                item,
                req_by_id.get(str(item.get("req_id", "")), requirements[0]),
                context_ids,
                index,
            )
            for index, item in enumerate(data, 1)
            if isinstance(item, dict)
        ]

    results: list[dict[str, str]] = []
    for req in requirements:
        req_id = str(req.get("req_id", ""))
        results.extend(fallback_gwt(req, contexts_by_req.get(req_id, [])))
    return results


def fallback_gwt(
    requirement: dict[str, Any],
    contexts: list[dict[str, str]] | None = None,
) -> list[dict[str, str]]:
    req_id = str(requirement.get("req_id", "REQ-001"))
    content = str(requirement.get("content", ""))
    evidence_ids = join_evidence_ids(contexts or [])
    return [
        {
            "ac_id": f"AC-{req_id}-01",
            "req_id": req_id,
            "type": "正常场景",
            "given": "用户满足该需求的前置条件",
            "when": content,
            "then": "系统应按需求描述完成对应功能，并给出明确反馈",
            "evidence_ids": evidence_ids,
        },
        {
            "ac_id": f"AC-{req_id}-02",
            "req_id": req_id,
            "type": "异常/边界场景",
            "given": "用户输入无效数据或系统处于异常条件",
            "when": "用户执行该功能",
            "then": "系统应阻止错误操作，展示可理解的错误提示，并保持数据一致",
            "evidence_ids": evidence_ids,
        },
    ]


def normalize_ac(
    item: Any,
    requirement: dict[str, Any],
    context_ids: dict[str, list[str]],
    index: int,
) -> dict[str, str]:
    if not isinstance(item, dict):
        item = {}
    req_id = str(item.get("req_id") or requirement.get("req_id") or "REQ-001")
    evidence_ids = item.get("evidence_ids") or context_ids.get(req_id, [])
    if isinstance(evidence_ids, list):
        evidence_ids = "、".join(str(evidence_id) for evidence_id in evidence_ids if evidence_id)
    return {
        "ac_id": str(item.get("ac_id") or f"AC-{req_id}-{index:02d}"),
        "req_id": req_id,
        "type": str(item.get("type") or "场景"),
        "given": str(item.get("given") or ""),
        "when": str(item.get("when") or ""),
        "then": str(item.get("then") or ""),
        "evidence_ids": str(evidence_ids or ""),
    }


def join_evidence_ids(contexts: list[dict[str, str]], limit: int = 2) -> str:
    return "、".join(
        context.get("evidence_id", "") for context in contexts[:limit] if context.get("evidence_id")
    )
