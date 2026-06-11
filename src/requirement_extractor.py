import re
from typing import Any

from .json_utils import extract_json
from .llm_client import QwenLLM


SYSTEM_PROMPT = "你是资深软件需求分析师，擅长从 PRD 和用户故事中抽取结构化需求。"


def extract_requirements(text: str, llm: QwenLLM | None = None) -> list[dict[str, Any]]:
    structured_requirements = extract_structured_requirements_from_text(text)
    if structured_requirements:
        return structured_requirements

    if llm:
        prompt = f"""
请从以下需求文档中抽取结构化需求。

要求：
1. 只抽取和软件功能、业务规则、接口、非功能质量有关的需求。
2. 如果原文没有需求编号，请自动生成 REQ-001、REQ-002。
3. 每条需求必须简洁、单一、可理解。
4. 只输出 JSON 数组，不要输出解释。

JSON 字段：
- req_id
- module
- actor
- content
- priority

文档内容：
```text
{text[:12000]}
```
"""
        data = extract_json(llm.chat(SYSTEM_PROMPT, prompt), default=[])
        if isinstance(data, list) and data:
            return [_normalize_requirement(item, index) for index, item in enumerate(data, 1)]

    return fallback_extract_requirements(text)


def extract_structured_requirements_from_text(text: str) -> list[dict[str, Any]]:
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip(" -\t")
        if not line or line.startswith("#"):
            continue
        lines.append(line)
    return extract_numbered_requirements(lines)


def fallback_extract_requirements(text: str) -> list[dict[str, Any]]:
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip(" -\t")
        if not line or line.startswith("#"):
            continue
        if re.match(r"^[一二三四五六七八九十]+、", line):
            continue
        lines.append(line)

    structured_requirements = extract_numbered_requirements(lines)
    if structured_requirements:
        return structured_requirements[:40]

    candidates: list[str] = []
    for line in lines:
        if re.search(r"(用户|系统|管理员|平台|应|需要|可以|支持|必须|允许|自动)", line):
            candidates.append(line)

    if not candidates:
        paragraphs = re.split(r"\n\s*\n", text)
        candidates = [p.strip().replace("\n", " ") for p in paragraphs if len(p.strip()) > 12]

    requirements = []
    for index, content in enumerate(candidates[:20], 1):
        requirements.append(
            {
                "req_id": f"REQ-{index:03d}",
                "module": guess_module(content),
                "actor": guess_actor(content),
                "content": content,
                "priority": "中",
            }
        )
    return requirements


def extract_numbered_requirements(lines: list[str]) -> list[dict[str, Any]]:
    requirements: list[dict[str, Any]] = []
    pattern = re.compile(r"^(REQ-[A-Z]+-\d+|API-\d+|NFR-\d+)\s*[：:]\s*(.+)$", re.I)
    for line in lines:
        match = pattern.match(line)
        if not match:
            continue
        req_id = match.group(1).upper()
        content = match.group(2).strip()
        requirements.append(
            {
                "req_id": req_id,
                "module": module_from_req_id(req_id, content),
                "actor": guess_actor(content),
                "content": content,
                "priority": "中",
            }
        )
    return requirements


def module_from_req_id(req_id: str, content: str) -> str:
    if req_id.startswith("REQ-AUTH"):
        return "登录与权限"
    if req_id.startswith("REQ-ROOM"):
        return "教室预约"
    if req_id.startswith("REQ-EQP"):
        return "设备预约"
    if req_id.startswith("REQ-FIX"):
        return "后勤报修"
    if req_id.startswith("REQ-MSG"):
        return "通知提醒"
    if req_id.startswith("REQ-DASH"):
        return "数据看板"
    if req_id.startswith("API"):
        return "接口服务"
    if req_id.startswith("NFR"):
        return "非功能需求"
    return guess_module(content)


def _normalize_requirement(item: Any, index: int) -> dict[str, str]:
    if not isinstance(item, dict):
        item = {"content": str(item)}
    content = str(item.get("content") or item.get("description") or "").strip()
    return {
        "req_id": str(item.get("req_id") or f"REQ-{index:03d}").strip(),
        "module": str(item.get("module") or guess_module(content)).strip(),
        "actor": str(item.get("actor") or guess_actor(content)).strip(),
        "content": content,
        "priority": str(item.get("priority") or "中").strip(),
    }


def guess_module(content: str) -> str:
    module_keywords = {
        "登录": ["登录", "验证码", "密码", "认证"],
        "注册": ["注册", "开户"],
        "权限": ["权限", "角色", "管理员"],
        "任务管理": ["任务", "待办", "状态"],
        "通知": ["通知", "消息", "提醒"],
        "报表": ["报表", "统计", "导出"],
    }
    for module, keywords in module_keywords.items():
        if any(keyword in content for keyword in keywords):
            return module
    return "通用模块"


def guess_actor(content: str) -> str:
    for actor in ["管理员", "项目经理", "测试人员", "开发人员", "普通用户", "用户"]:
        if actor in content:
            return actor
    return "用户"
