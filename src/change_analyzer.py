from __future__ import annotations

import difflib
from typing import Any


def build_version_compare(
    old_requirements: list[dict[str, Any]],
    new_requirements: list[dict[str, Any]],
) -> dict[str, Any]:
    old_by_id = {str(item.get("req_id", "")): item for item in old_requirements}
    new_by_id = {str(item.get("req_id", "")): item for item in new_requirements}
    matched_old: set[str] = set()
    matched_new: set[str] = set()
    changes: list[dict[str, Any]] = []

    for req_id, new_req in new_by_id.items():
        old_req = old_by_id.get(req_id)
        if not old_req:
            continue
        matched_old.add(req_id)
        matched_new.add(req_id)
        similarity = text_similarity(old_req.get("content", ""), new_req.get("content", ""))
        status = "unchanged" if similarity >= 0.96 else "modified"
        changes.append(change_row(status, old_req, new_req, similarity))

    for new_req in new_requirements:
        req_id = str(new_req.get("req_id", ""))
        if req_id in matched_new:
            continue
        candidate = best_match(new_req, old_requirements, matched_old)
        if candidate and candidate[1] >= 0.74:
            old_req, similarity = candidate
            old_id = str(old_req.get("req_id", ""))
            matched_old.add(old_id)
            matched_new.add(req_id)
            changes.append(change_row("modified", old_req, new_req, similarity))

    for new_req in new_requirements:
        req_id = str(new_req.get("req_id", ""))
        if req_id not in matched_new:
            changes.append(change_row("added", None, new_req, 0))

    for old_req in old_requirements:
        req_id = str(old_req.get("req_id", ""))
        if req_id not in matched_old:
            changes.append(change_row("removed", old_req, None, 0))

    ordered = sorted(changes, key=lambda item: status_order(item["status"]))
    summary = build_summary(ordered)
    return {
        "summary": summary,
        "changes": ordered,
        "change_impact_summary": build_impact_summary(ordered),
        "rework_estimate": summary["total_rework_hours"],
    }


def best_match(
    new_req: dict[str, Any],
    old_requirements: list[dict[str, Any]],
    matched_old: set[str],
) -> tuple[dict[str, Any], float] | None:
    best: tuple[dict[str, Any], float] | None = None
    for old_req in old_requirements:
        old_id = str(old_req.get("req_id", ""))
        if old_id in matched_old:
            continue
        module_bonus = 0.08 if old_req.get("module") == new_req.get("module") else 0
        score = text_similarity(old_req.get("content", ""), new_req.get("content", "")) + module_bonus
        if not best or score > best[1]:
            best = (old_req, min(score, 1.0))
    return best


def change_row(
    status: str,
    old_req: dict[str, Any] | None,
    new_req: dict[str, Any] | None,
    similarity: float,
) -> dict[str, Any]:
    req = new_req or old_req or {}
    req_id = str(req.get("req_id", ""))
    module = str(req.get("module", "通用模块"))
    old_content = str((old_req or {}).get("content", ""))
    new_content = str((new_req or {}).get("content", ""))
    impact = impact_level(status, old_content, new_content, module)
    rework = rework_hours(status, impact, old_content, new_content)
    return {
        "req_id": req_id,
        "old_req_id": str((old_req or {}).get("req_id", "")),
        "new_req_id": str((new_req or {}).get("req_id", "")),
        "module": module,
        "status": status,
        "status_label": status_label(status),
        "similarity": round(similarity, 3),
        "old_content": old_content,
        "new_content": new_content,
        "diff_summary": diff_summary(old_content, new_content, status),
        "impact_level": impact,
        "estimated_rework_hours": rework,
        "affected_objects": affected_objects(status, module, old_content + new_content),
        "pm_action": pm_action(status, impact),
    }


def build_summary(changes: list[dict[str, Any]]) -> dict[str, Any]:
    counts = {key: 0 for key in ["added", "removed", "modified", "unchanged"]}
    for item in changes:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    total_rework = sum(int(item.get("estimated_rework_hours", 0) or 0) for item in changes)
    high_impact = sum(1 for item in changes if item.get("impact_level") == "高")
    return {
        "total": len(changes),
        "added": counts["added"],
        "removed": counts["removed"],
        "modified": counts["modified"],
        "unchanged": counts["unchanged"],
        "high_impact": high_impact,
        "total_rework_hours": total_rework,
        "pm_conclusion": conclusion(counts, total_rework, high_impact),
    }


def build_impact_summary(changes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    actionable = [item for item in changes if item["status"] != "unchanged"]
    return [
        {
            "req_id": item["req_id"],
            "status": item["status_label"],
            "impact_level": item["impact_level"],
            "rework_hours": item["estimated_rework_hours"],
            "affected_objects": item["affected_objects"],
            "pm_action": item["pm_action"],
        }
        for item in actionable
    ]


def text_similarity(left: Any, right: Any) -> float:
    return difflib.SequenceMatcher(None, normalize_text(left), normalize_text(right)).ratio()


def normalize_text(value: Any) -> str:
    return " ".join(str(value or "").lower().split())


def diff_summary(old: str, new: str, status: str) -> str:
    if status == "added":
        return "新增需求，需要补充验收标准、测试用例和任务排期。"
    if status == "removed":
        return "删除需求，需要确认对应任务和测试是否取消。"
    if status == "unchanged":
        return "需求内容基本未变化，可沿用原评审结论。"
    old_words = set(normalize_text(old).split())
    new_words = set(normalize_text(new).split())
    added = list(new_words - old_words)[:5]
    removed = list(old_words - new_words)[:5]
    pieces = []
    if added:
        pieces.append("新增表达：" + "、".join(added))
    if removed:
        pieces.append("删除表达：" + "、".join(removed))
    return "；".join(pieces) or "需求文本发生调整，需要复核验收边界。"


def impact_level(status: str, old: str, new: str, module: str) -> str:
    text = old + new + module
    if status in {"added", "removed"}:
        base = 2
    elif status == "modified":
        base = 1
    else:
        base = 0
    high_terms = ["权限", "认证", "安全", "接口", "API", "数据", "报表", "导出", "实时", "并发", "NFR"]
    base += sum(1 for term in high_terms if term in text)
    if base >= 4:
        return "高"
    if base >= 2:
        return "中"
    return "低"


def rework_hours(status: str, impact: str, old: str, new: str) -> int:
    if status == "unchanged":
        return 0
    base = {"added": 10, "removed": 4, "modified": 6}.get(status, 4)
    base += {"高": 8, "中": 4, "低": 1}.get(impact, 2)
    if abs(len(new) - len(old)) > 80:
        base += 3
    return base


def affected_objects(status: str, module: str, text: str) -> str:
    objects = ["验收标准", "测试用例"]
    if status != "removed":
        objects.append("WBS任务")
    if any(term in text for term in ["接口", "API", "数据", "权限", "安全", "并发", "实时"]):
        objects.extend(["技术评审", "风险矩阵"])
    if module:
        objects.append(f"{module}模块")
    return "、".join(dict.fromkeys(objects))


def pm_action(status: str, impact: str) -> str:
    if status == "added":
        return "组织需求评审，补充验收标准和任务排期。"
    if status == "removed":
        return "确认范围删减原因，同步取消相关任务和测试。"
    if status == "modified" and impact == "高":
        return "安排产品、技术、测试联合复审，并重新估算工期。"
    if status == "modified":
        return "复核变更点，更新验收标准和测试用例。"
    return "维持原计划，进入常规跟踪。"


def status_label(status: str) -> str:
    return {
        "added": "新增",
        "removed": "删除",
        "modified": "修改",
        "unchanged": "未变化",
    }.get(status, status)


def status_order(status: str) -> int:
    return {"added": 0, "modified": 1, "removed": 2, "unchanged": 3}.get(status, 9)


def conclusion(counts: dict[str, int], rework: int, high_impact: int) -> str:
    if high_impact:
        return f"本次变更包含 {high_impact} 个高影响项，建议先冻结范围并召开专项评审。"
    if rework >= 30:
        return "本次变更返工量较高，建议调整迭代计划并增加测试缓冲。"
    if counts.get("added") or counts.get("modified"):
        return "本次变更可控，但需要同步更新验收标准、测试用例和任务拆解。"
    return "本次版本变化较小，可沿用当前项目计划。"
