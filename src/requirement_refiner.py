from __future__ import annotations

from typing import Any

from .llm_client import QwenLLM


SYSTEM_PROMPT = "你是资深软件需求分析师，擅长把模糊需求改写为可验收、可测试、可排期的需求描述。"


def refine_requirement(
    requirement: dict[str, Any],
    question: str,
    answer: str,
    contexts: list[dict[str, Any]] | None = None,
    llm: QwenLLM | None = None,
) -> dict[str, Any]:
    original = str(requirement.get("content", "")).strip()
    question = str(question or "").strip()
    answer = str(answer or "").strip()
    contexts = contexts or []
    if llm and answer:
        try:
            refined = refine_with_llm(original, question, answer, contexts, llm)
        except Exception:
            refined = fallback_refine(original, question, answer)
    else:
        refined = fallback_refine(original, question, answer)

    return {
        "req_id": requirement.get("req_id", ""),
        "module": requirement.get("module", ""),
        "original_requirement": original,
        "clarification_question": question,
        "pm_answer": answer,
        "refined_requirement": refined,
        "quality_gain": quality_gain(original, refined),
        "next_step": "请 PM 复核补全后的量化指标、异常场景和验收边界，再标记为已补全。",
        "evidence_ids": "、".join(str(item.get("evidence_id", "")) for item in contexts[:4] if item.get("evidence_id")),
        "mode": "qwen" if llm and answer else "rule-fallback",
    }


def refine_with_llm(
    original: str,
    question: str,
    answer: str,
    contexts: list[dict[str, Any]],
    llm: QwenLLM,
) -> str:
    evidence = "\n".join(
        f"- {item.get('evidence_id')}: {item.get('title')} {item.get('excerpt') or item.get('content', '')[:160]}"
        for item in contexts[:4]
    )
    prompt = f"""
请根据 PM 的澄清回答，改写需求。要求：
1. 只输出一段最终需求，不要解释。
2. 保留原需求的业务意图。
3. 尽量加入量化指标、边界条件、异常反馈或验收口径。
4. 表述要适合放入 PRD。

原需求：
{original}

澄清问题：
{question}

PM/业务方回答：
{answer}

RAG 证据：
{evidence}
"""
    return llm.chat(SYSTEM_PROMPT, prompt).strip() or fallback_refine(original, question, answer)


def fallback_refine(original: str, question: str, answer: str) -> str:
    if not answer:
        return original
    refined = original.rstrip("。；; ")
    answer_text = answer.rstrip("。；; ")
    if any(marker in answer_text for marker in ["P95", "秒", "分钟", "并发", "%", "不超过", "至少", "最大", "最小"]):
        return f"{refined}；验收时应满足：{answer_text}。"
    if "谁" in question or "角色" in question or "权限" in question:
        return f"{refined}；适用角色和权限边界为：{answer_text}。"
    if "异常" in question or "失败" in question or "边界" in question:
        return f"{refined}；异常和边界场景处理规则为：{answer_text}。"
    return f"{refined}；补充说明：{answer_text}。"


def quality_gain(original: str, refined: str) -> dict[str, Any]:
    quant_terms = ["P95", "秒", "分钟", "并发", "%", "不超过", "至少", "最大", "最小", "错误", "提示"]
    before = sum(1 for term in quant_terms if term in original)
    after = sum(1 for term in quant_terms if term in refined)
    return {
        "quantified_terms_before": before,
        "quantified_terms_after": after,
        "improved": after > before or len(refined) > len(original),
    }
