from html import escape
from typing import Any


CATEGORY_STYLE = {
    "quality_guidelines": {
        "label": "质量规范库",
        "color": "#2563eb",
        "fill": "#eff6ff",
    },
    "test_case_templates": {
        "label": "测试模板库",
        "color": "#059669",
        "fill": "#ecfdf5",
    },
    "history_examples": {
        "label": "历史案例库",
        "color": "#d97706",
        "fill": "#fffbeb",
    },
}


def render_rag_flow_html(
    requirement: dict[str, Any],
    contexts: list[dict[str, str]],
    acceptance_criteria: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
) -> str:
    req_id = str(requirement.get("req_id", "REQ"))
    req_acs = [item for item in acceptance_criteria if item.get("req_id") == req_id]
    req_cases = [item for item in test_cases if item.get("req_id") == req_id]
    top_contexts = contexts[:4]

    query_text = contexts[0].get("query", "") if contexts else requirement.get("content", "")
    evidence_ids = sorted(
        {
            item.strip()
            for ac in req_acs
            for item in str(ac.get("evidence_ids", "")).replace(",", "、").split("、")
            if item.strip()
        }
    )

    category_counts = {}
    for context in top_contexts:
        category = context.get("category", "")
        category_counts[category] = category_counts.get(category, 0) + 1

    evidence_list = "".join(
        f"""
        <li>
          <b>{escape(context.get("evidence_id", ""))}</b>
          <span>{escape(CATEGORY_STYLE.get(context.get("category", ""), {}).get("label", context.get("category", "")))}</span>
          <em>score={escape(context.get("score", ""))}</em>
          <small>{escape(compact(context.get("match_reason", ""), 42))}</small>
        </li>
        """
        for context in top_contexts
    )
    if not evidence_list:
        evidence_list = "<li>暂无检索证据</li>"

    knowledge_detail = "".join(
        f"<li>{style['label']}：{category_counts.get(category, 0)} 条召回</li>"
        for category, style in CATEGORY_STYLE.items()
    )

    nodes = [
        node(
            "node-req",
            "需求",
            req_id,
            compact(str(requirement.get("module", "通用模块")), 16),
            f"""
            <b>原始需求</b>
            <p>{escape(str(requirement.get("content", "")))}</p>
            """,
        ),
        node(
            "node-query",
            "检索查询",
            "Requirement-aware query",
            "由需求编号、模块、角色、描述拼接",
            f"""
            <b>检索查询</b>
            <p>{escape(query_text)}</p>
            """,
        ),
        node(
            "node-kb",
            "三层知识库",
            "规范 · 模板 · 案例",
            "按语义相似度与关键词混合召回",
            f"""
            <b>召回分布</b>
            <ul>{knowledge_detail}</ul>
            """,
        ),
        node(
            "node-evidence",
            "RAG证据",
            f"{len(top_contexts)} 条证据",
            "带 evidence_id、score、命中原因",
            f"""
            <b>Top 证据</b>
            <ul>{evidence_list}</ul>
            """,
        ),
        node(
            "node-prompt",
            "Prompt注入",
            f"{len(evidence_ids) or len(top_contexts)} 个引用ID",
            "生成时强制引用 evidence_ids",
            f"""
            <b>证据注入</b>
            <p>引用证据：{escape("、".join(evidence_ids[:6]) or "待生成引用")}</p>
            <p>模型输入包含需求、审计结果、RAG 证据摘要。</p>
            """,
        ),
        node(
            "node-output",
            "生成输出",
            f"{len(req_acs)} 条GWT · {len(req_cases)} 条用例",
            "结果可追溯到证据ID",
            f"""
            <b>输出结果</b>
            <ul>
              <li>验收标准：{len(req_acs)} 条</li>
              <li>测试用例：{len(req_cases)} 条</li>
              <li>追溯字段：source_ac_id / evidence_ids</li>
            </ul>
            """,
        ),
    ]

    return f"""
    <div class="rag-card">
      <style>
        * {{
          box-sizing: border-box;
        }}
        body {{
          margin: 0;
          background: transparent;
        }}
        .rag-card {{
          font-family: Inter, "Microsoft YaHei", Arial, sans-serif;
          width: 100%;
          min-height: 430px;
          padding: 18px 20px 16px;
          border: 1px solid #dbe4ef;
          border-radius: 14px;
          background:
            radial-gradient(circle at 16% 18%, rgba(37,99,235,.08), transparent 24%),
            radial-gradient(circle at 82% 15%, rgba(5,150,105,.08), transparent 22%),
            linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
          color: #0f172a;
          overflow: visible;
        }}
        .rag-head {{
          display: flex;
          justify-content: space-between;
          align-items: flex-start;
          gap: 16px;
          margin-bottom: 18px;
        }}
        .rag-title {{
          font-size: 18px;
          line-height: 1.2;
          font-weight: 760;
          letter-spacing: 0;
        }}
        .rag-sub {{
          margin-top: 5px;
          color: #64748b;
          font-size: 12px;
        }}
        .rag-legend {{
          display: flex;
          gap: 8px;
          flex-wrap: wrap;
          justify-content: flex-end;
        }}
        .rag-chip {{
          height: 28px;
          display: inline-flex;
          align-items: center;
          padding: 0 10px;
          border-radius: 999px;
          font-size: 12px;
          font-weight: 650;
          border: 1px solid #cbd5e1;
          background: #fff;
          white-space: nowrap;
        }}
        .flow {{
          position: relative;
          height: 315px;
          max-width: 1120px;
          margin: 0 auto;
        }}
        .flow svg {{
          position: absolute;
          inset: 0;
          width: 100%;
          height: 100%;
          pointer-events: none;
        }}
        .node {{
          position: absolute;
          width: 150px;
          min-height: 84px;
          padding: 13px 14px;
          border: 1px solid #cbd5e1;
          border-radius: 14px;
          background: rgba(255,255,255,.95);
          box-shadow: 0 12px 28px rgba(15, 23, 42, .08);
          transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease;
          cursor: default;
        }}
        .node:hover {{
          transform: translateY(-3px);
          box-shadow: 0 18px 40px rgba(15, 23, 42, .16);
          border-color: #2563eb;
          z-index: 20;
        }}
        .node-label {{
          color: #64748b;
          font-size: 11px;
          font-weight: 720;
          text-transform: uppercase;
          letter-spacing: .02em;
        }}
        .node-main {{
          margin-top: 7px;
          color: #0f172a;
          font-size: 15px;
          line-height: 1.25;
          font-weight: 770;
        }}
        .node-sub {{
          margin-top: 7px;
          color: #475569;
          font-size: 11px;
          line-height: 1.35;
        }}
        .tooltip {{
          display: none;
          position: absolute;
          left: 50%;
          top: calc(100% + 12px);
          width: 300px;
          transform: translateX(-50%);
          padding: 12px 14px;
          border: 1px solid #cbd5e1;
          border-radius: 12px;
          background: #0f172a;
          color: #e2e8f0;
          box-shadow: 0 22px 46px rgba(15, 23, 42, .28);
          font-size: 12px;
          line-height: 1.45;
          z-index: 50;
        }}
        .node:hover .tooltip {{
          display: block;
        }}
        .tooltip b {{
          display: block;
          color: #fff;
          margin-bottom: 6px;
          font-size: 13px;
        }}
        .tooltip p {{
          margin: 0 0 7px;
        }}
        .tooltip ul {{
          margin: 0;
          padding-left: 16px;
        }}
        .tooltip li {{
          margin-bottom: 6px;
        }}
        .tooltip span {{
          margin-left: 6px;
          color: #bfdbfe;
        }}
        .tooltip em {{
          margin-left: 6px;
          color: #bbf7d0;
          font-style: normal;
        }}
        .tooltip small {{
          display: block;
          color: #cbd5e1;
          margin-top: 2px;
        }}
        .node-req {{ left: 1%; top: 112px; border-color: #94a3b8; }}
        .node-query {{ left: 18%; top: 112px; border-color: #64748b; }}
        .node-kb {{ left: 35%; top: 112px; border-color: #7c3aed; }}
        .node-evidence {{ left: 52%; top: 112px; border-color: #d97706; }}
        .node-prompt {{ left: 69%; top: 112px; border-color: #2563eb; }}
        .node-output {{ left: 86%; top: 112px; border-color: #16a34a; }}
        .flow-note {{
          position: absolute;
          left: 50%;
          bottom: 2px;
          transform: translateX(-50%);
          color: #64748b;
          font-size: 12px;
          white-space: nowrap;
        }}
        @media (max-width: 920px) {{
          .rag-card {{ min-height: 760px; }}
          .flow {{ height: 650px; }}
          .node {{ left: 50% !important; transform: translateX(-50%); }}
          .node:hover {{ transform: translateX(-50%) translateY(-3px); }}
          .node-req {{ top: 0; }}
          .node-query {{ top: 105px; }}
          .node-kb {{ top: 210px; }}
          .node-evidence {{ top: 315px; }}
          .node-prompt {{ top: 420px; }}
          .node-output {{ top: 525px; }}
          .flow svg {{ display: none; }}
        }}
      </style>
      <div class="rag-head">
        <div>
          <div class="rag-title">RA-RAG 证据流 · {escape(req_id)}</div>
          <div class="rag-sub">悬停节点查看检索查询、证据命中、Prompt 注入和输出追溯信息。</div>
        </div>
        <div class="rag-legend">
          <span class="rag-chip" style="border-color:#2563eb;color:#2563eb;background:#eff6ff;">质量规范</span>
          <span class="rag-chip" style="border-color:#059669;color:#059669;background:#ecfdf5;">测试模板</span>
          <span class="rag-chip" style="border-color:#d97706;color:#d97706;background:#fffbeb;">历史案例</span>
        </div>
      </div>
      <div class="flow">
        <svg viewBox="0 0 1120 315" preserveAspectRatio="none">
          <defs>
            <marker id="arrow" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto" markerUnits="strokeWidth">
              <path d="M0,0 L10,4 L0,8 z" fill="#94a3b8"/>
            </marker>
          </defs>
          <path d="M150 154 C190 154, 195 154, 235 154" stroke="#94a3b8" stroke-width="2.2" fill="none" marker-end="url(#arrow)"/>
          <path d="M340 154 C380 154, 385 154, 425 154" stroke="#94a3b8" stroke-width="2.2" fill="none" marker-end="url(#arrow)"/>
          <path d="M530 154 C570 154, 575 154, 615 154" stroke="#94a3b8" stroke-width="2.2" fill="none" marker-end="url(#arrow)"/>
          <path d="M720 154 C760 154, 765 154, 805 154" stroke="#94a3b8" stroke-width="2.2" fill="none" marker-end="url(#arrow)"/>
          <path d="M910 154 C950 154, 955 154, 995 154" stroke="#94a3b8" stroke-width="2.2" fill="none" marker-end="url(#arrow)"/>
        </svg>
        {''.join(nodes)}
        <div class="flow-note">需求 → 查询 → 知识库 → 证据 → Prompt → GWT / 测试用例</div>
      </div>
    </div>
    """


def node(css_class: str, label: str, main: str, sub: str, tooltip: str) -> str:
    return f"""
    <div class="node {css_class}">
      <div class="node-label">{escape(label)}</div>
      <div class="node-main">{escape(main)}</div>
      <div class="node-sub">{escape(sub)}</div>
      <div class="tooltip">{tooltip}</div>
    </div>
    """


def compact(text: str, length: int) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= length:
        return cleaned
    return cleaned[:length] + "..."
