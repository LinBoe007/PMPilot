from dataclasses import dataclass
from pathlib import Path
from typing import Any
from collections import Counter
import math
import re


@dataclass
class KnowledgeDoc:
    doc_id: str
    category: str
    title: str
    content: str


class RequirementAwareRetriever:
    def __init__(self, docs: list[KnowledgeDoc]):
        self.docs = docs
        self.doc_vectors = [text_vector(doc.content) for doc in docs]

    @classmethod
    def from_knowledge_dir(cls, knowledge_dir: str | Path) -> "RequirementAwareRetriever":
        docs: list[KnowledgeDoc] = []
        base = Path(knowledge_dir)
        for path in sorted(base.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            docs.extend(split_markdown_doc(path.stem, text))
        return cls(docs)

    def retrieve(self, requirement: dict[str, Any], top_k: int = 4) -> list[dict[str, str]]:
        query = " ".join(
            [
                str(requirement.get("module", "")),
                str(requirement.get("actor", "")),
                str(requirement.get("content", "")),
            ]
        )
        query_vec = text_vector(query)
        scored = [
            (index, hybrid_score(query, self.docs[index], query_vec, doc_vec))
            for index, doc_vec in enumerate(self.doc_vectors)
        ]
        ranked = sorted(scored, key=lambda item: item[1], reverse=True)[:top_k]

        results = []
        for rank, (index, score) in enumerate(ranked, 1):
            doc = self.docs[index]
            evidence_id = f"E-{requirement.get('req_id', 'REQ')}-{rank:02d}"
            results.append(
                {
                    "evidence_id": evidence_id,
                    "req_id": str(requirement.get("req_id", "")),
                    "doc_id": doc.doc_id,
                    "category": doc.category,
                    "title": doc.title,
                    "content": doc.content,
                    "excerpt": make_excerpt(doc.content),
                    "score": f"{score:.3f}",
                    "query": query,
                    "match_reason": match_reason(query, doc),
                }
            )
        return results


def split_markdown_doc(category: str, text: str) -> list[KnowledgeDoc]:
    sections: list[KnowledgeDoc] = []
    current_title = category
    current_lines: list[str] = []

    def flush() -> None:
        if current_lines:
            content = "\n".join(current_lines).strip()
            if content:
                sections.append(
                    KnowledgeDoc(
                        doc_id=f"{category}-{len(sections) + 1}",
                        category=category,
                        title=current_title,
                        content=content,
                    )
                )

    for line in text.splitlines():
        if line.startswith("#"):
            flush()
            current_title = line.lstrip("#").strip() or category
            current_lines = []
        else:
            current_lines.append(line)
    flush()

    if not sections:
        sections.append(KnowledgeDoc(category, category, category, text))
    return sections


def text_vector(text: str) -> Counter[str]:
    cleaned = "".join(ch for ch in text.lower() if not ch.isspace())
    tokens: list[str] = []
    for n in (2, 3, 4):
        tokens.extend(cleaned[i : i + n] for i in range(max(len(cleaned) - n + 1, 0)))
    return Counter(tokens)


def cosine_score(left: Counter[str], right: Counter[str]) -> float:
    if not left or not right:
        return 0.0
    common = set(left) & set(right)
    dot = sum(left[token] * right[token] for token in common)
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def hybrid_score(
    query: str,
    doc: KnowledgeDoc,
    query_vec: Counter[str],
    doc_vec: Counter[str],
) -> float:
    vector_score = cosine_score(query_vec, doc_vec)
    keywords = extract_keywords(query)
    keyword_hits = sum(1 for keyword in keywords if keyword and keyword in doc.content)
    keyword_score = min(keyword_hits / 5, 1.0)

    category_boost = 0.0
    if doc.category == "quality_guidelines":
        category_boost += 0.08
    if doc.category == "test_case_templates":
        category_boost += 0.06
    if doc.category == "history_examples":
        category_boost += 0.04

    return vector_score * 0.72 + keyword_score * 0.2 + category_boost


def extract_keywords(text: str) -> list[str]:
    chinese_terms = re.findall(r"[\u4e00-\u9fff]{2,}", text)
    ascii_terms = re.findall(r"[A-Za-z0-9_]{3,}", text)
    terms = chinese_terms + ascii_terms
    stop_words = {"用户", "系统", "可以", "需要", "支持", "进行", "当前", "普通用户"}
    return [term for term in terms if term not in stop_words][:12]


def match_reason(query: str, doc: KnowledgeDoc) -> str:
    hits = [keyword for keyword in extract_keywords(query) if keyword in doc.content]
    reasons = []
    if hits:
        reasons.append("关键词命中：" + "、".join(hits[:5]))
    if doc.category == "quality_guidelines":
        reasons.append("质量规范库")
    elif doc.category == "test_case_templates":
        reasons.append("测试模板库")
    elif doc.category == "history_examples":
        reasons.append("历史案例库")
    return "；".join(reasons) if reasons else "语义相似召回"


def make_excerpt(content: str, length: int = 120) -> str:
    cleaned = " ".join(content.split())
    if len(cleaned) <= length:
        return cleaned
    return cleaned[:length] + "..."
