def build_rag_evidence_rows(
    contexts_by_req: dict[str, list[dict[str, str]]],
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for req_id, contexts in contexts_by_req.items():
        for context in contexts:
            rows.append(
                {
                    "需求编号": req_id,
                    "证据ID": context.get("evidence_id", ""),
                    "知识库": context.get("category", ""),
                    "标题": context.get("title", ""),
                    "相似度": context.get("score", ""),
                    "命中原因": context.get("match_reason", ""),
                    "检索查询": context.get("query", ""),
                    "片段摘要": context.get("excerpt", ""),
                }
            )
    return rows
