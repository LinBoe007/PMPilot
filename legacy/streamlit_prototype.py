import os
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

from src.document_loader import load_uploaded_file
from src.export_service import to_excel_bytes, to_markdown_report
from src.gwt_generator import generate_gwt_batch
from src.llm_client import LLMConfig, QwenLLM
from src.rag_retriever import RequirementAwareRetriever
from src.rag_report import build_rag_evidence_rows
from src.rag_visualizer import render_rag_flow_html
from src.requirement_auditor import audit_requirements
from src.requirement_extractor import extract_requirements
from src.test_case_generator import generate_test_cases_batch
from src.traceability import build_traceability_matrix, coverage_rate


load_dotenv()

BASE_DIR = Path(__file__).parent
KNOWLEDGE_DIR = BASE_DIR / "data" / "knowledge"
SAMPLE_PRD = BASE_DIR / "data" / "samples" / "sample_prd.md"


st.set_page_config(
    page_title="RA-RAG 需求智能分析平台",
    page_icon="R",
    layout="wide",
)

APP_CSS = """
<style>
  #MainMenu, footer, [data-testid="stDecoration"], [data-testid="stToolbar"] {
    visibility: hidden;
    height: 0;
  }
  .block-container {
    max-width: 1320px;
    padding-top: 1.3rem;
    padding-bottom: 2.4rem;
  }
  h1 {
    letter-spacing: 0;
  }
  [data-testid="stMetric"] {
    padding: 16px 18px;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
    box-shadow: 0 10px 26px rgba(15, 23, 42, 0.04);
  }
  [data-testid="stMetricLabel"] {
    color: #64748b;
    font-size: 12px;
  }
  [data-testid="stMetricValue"] {
    color: #0f172a;
    font-weight: 760;
  }
  .app-hero {
    padding: 18px 20px;
    border: 1px solid #dbe4ef;
    border-radius: 14px;
    background:
      linear-gradient(120deg, rgba(37, 99, 235, .08), rgba(5, 150, 105, .08)),
      #ffffff;
    margin-bottom: 16px;
  }
  .app-hero-title {
    font-size: 28px;
    line-height: 1.2;
    font-weight: 800;
    color: #0f172a;
  }
  .app-hero-sub {
    margin-top: 7px;
    color: #475569;
    font-size: 14px;
  }
  .flow-pill-row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 14px;
  }
  .flow-pill {
    padding: 6px 10px;
    border: 1px solid #cbd5e1;
    border-radius: 999px;
    background: rgba(255,255,255,.82);
    color: #334155;
    font-size: 12px;
    font-weight: 650;
  }
  .soft-callout {
    padding: 12px 14px;
    border: 1px solid #bfdbfe;
    border-radius: 12px;
    background: #eff6ff;
    color: #1e3a8a;
    font-size: 13px;
    margin-bottom: 12px;
  }
  div[data-testid="stTabs"] button {
    font-weight: 650;
  }
</style>
"""
st.markdown(APP_CSS, unsafe_allow_html=True)


def build_llm() -> QwenLLM | None:
    api_key = st.session_state.get("api_key") or os.getenv("DASHSCOPE_API_KEY", "")
    if not api_key:
        return None
    return QwenLLM(
        LLMConfig(
            api_key=api_key,
            model=st.session_state.get("model", "qwen-plus"),
            base_url=st.session_state.get(
                "base_url",
                "https://dashscope.aliyuncs.com/compatible-mode/v1",
            ),
            temperature=0.2,
        )
    )


def run_pipeline(text: str, use_llm: bool, max_requirements: int) -> dict:
    llm = build_llm() if use_llm else None
    retriever = RequirementAwareRetriever.from_knowledge_dir(KNOWLEDGE_DIR)

    requirements = extract_requirements(text, llm)[:max_requirements]
    audits = audit_requirements(requirements)

    all_contexts = {}
    for req in requirements:
        contexts = retriever.retrieve(req, top_k=4)
        all_contexts[req["req_id"]] = contexts

    all_acs = generate_gwt_batch(requirements, audits, all_contexts, llm)
    all_cases = generate_test_cases_batch(requirements, all_acs, all_contexts, llm)
    traceability = build_traceability_matrix(
        requirements, audits, all_acs, all_cases, all_contexts
    )

    return {
        "requirements": requirements,
        "audits": audits,
        "contexts": all_contexts,
        "rag_evidence": build_rag_evidence_rows(all_contexts),
        "acceptance_criteria": all_acs,
        "test_cases": all_cases,
        "traceability": traceability,
    }


def show_dataframe(title: str, rows: list[dict]) -> None:
    st.subheader(title)
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("暂无数据")


st.markdown(
    """
    <div class="app-hero">
      <div class="app-hero-title">RA-RAG 需求智能分析平台</div>
      <div class="app-hero-sub">用需求感知检索把 PRD 转换为可追溯的验收标准和测试用例。</div>
      <div class="flow-pill-row">
        <span class="flow-pill">PRD 上传</span>
        <span class="flow-pill">规则审计</span>
        <span class="flow-pill">RAG 证据召回</span>
        <span class="flow-pill">Qwen 生成</span>
        <span class="flow-pill">证据追溯</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Qwen 配置")
    st.text_input(
        "DASHSCOPE_API_KEY",
        value=os.getenv("DASHSCOPE_API_KEY", ""),
        type="password",
        key="api_key",
        help="也可以写入 .env 文件。",
    )
    st.selectbox(
        "模型",
        ["qwen-plus", "qwen-turbo", "qwen-flash", "qwen-max"],
        key="model",
    )
    st.text_input(
        "Base URL",
        value=os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
        key="base_url",
    )
    use_llm = st.toggle("使用 Qwen API 生成", value=True)
    max_requirements = st.slider("最多分析需求数", min_value=1, max_value=10, value=5)

    st.divider()
    st.write("核心流程")
    st.write("PRD -> 需求抽取 -> 需求审计 -> RA-RAG -> GWT -> 测试用例 -> 导出")

with st.container(border=True):
    input_col, action_col = st.columns([3, 1], vertical_alignment="bottom")
    with input_col:
        uploaded = st.file_uploader(
            "上传需求文档",
            type=["md", "txt", "docx", "pdf", "xlsx", "csv"],
        )
    with action_col:
        sample_clicked = st.button("使用内置示例 PRD", use_container_width=True)
        analyze_clicked = st.button("开始分析", type="primary", use_container_width=True)

if sample_clicked:
    st.session_state["document_text"] = SAMPLE_PRD.read_text(encoding="utf-8")
    st.success("已载入内置示例 PRD，可以点击“开始分析”。")

if uploaded:
    st.session_state["document_text"] = load_uploaded_file(uploaded.name, uploaded.getvalue())
    st.success(f"已读取文件：{uploaded.name}")

text = st.session_state.get("document_text", "")
if text:
    with st.expander("查看文档文本", expanded=False):
        st.text_area("文档内容", value=text, height=220)

if analyze_clicked:
    if not text:
        st.warning("请先上传文档，或使用内置示例 PRD。")
    elif use_llm and not st.session_state.get("api_key"):
        st.warning("你开启了 Qwen API 生成，请先填写 DASHSCOPE_API_KEY。")
    else:
        with st.spinner("正在进行需求分析和测试用例生成..."):
            try:
                st.session_state["result"] = run_pipeline(text, use_llm, max_requirements)
                st.success("分析完成。")
            except Exception as exc:
                st.error(f"分析失败：{exc}")

result = st.session_state.get("result")
if result:
    requirements = result["requirements"]
    audits = result["audits"]
    acs = result["acceptance_criteria"]
    cases = result["test_cases"]
    traceability = result["traceability"]
    rag_evidence = result["rag_evidence"]

    metric_cols = st.columns(6)
    metric_cols[0].metric("需求数量", len(requirements))
    issue_count = sum(
        0 if a.get("issues") == ["未发现明显问题"] else len(a.get("issues", []))
        for a in audits
    )
    metric_cols[1].metric("审计问题", issue_count)
    metric_cols[2].metric("验收标准", len(acs))
    metric_cols[3].metric("测试用例", len(cases))
    metric_cols[4].metric("覆盖率", f"{coverage_rate(traceability):.0%}")
    metric_cols[5].metric("RAG证据", len(rag_evidence))

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
        ["需求列表", "质量审计", "RAG证据链", "验收标准", "测试用例", "追溯矩阵"]
    )

    with tab1:
        show_dataframe("需求列表", requirements)

    with tab2:
        show_dataframe("需求质量审计", audits)

    with tab3:
        st.markdown(
            """
            <div class="soft-callout">
              交互图只保留核心证据流。把鼠标悬停在节点上，可查看检索查询、召回证据、Prompt 注入和输出追溯细节。
            </div>
            """,
            unsafe_allow_html=True,
        )
        select_col, summary_col = st.columns([1, 2], vertical_alignment="center")
        with select_col:
            selected_req_id = st.selectbox(
                "选择需求",
                [req["req_id"] for req in requirements],
                key="rag_visual_req_id",
            )
        selected_requirement = next(
            req for req in requirements if req["req_id"] == selected_req_id
        )
        selected_contexts = result["contexts"].get(selected_req_id, [])
        selected_acs = [item for item in acs if item.get("req_id") == selected_req_id]
        selected_cases = [item for item in cases if item.get("req_id") == selected_req_id]
        with summary_col:
            st.caption(
                f"当前需求召回 {len(selected_contexts)} 条证据，生成 "
                f"{len(selected_acs)} 条验收标准和 {len(selected_cases)} 条测试用例。"
            )
        components.html(
            render_rag_flow_html(selected_requirement, selected_contexts, acs, cases),
            height=505,
            scrolling=False,
        )

        with st.expander("查看 RAG 检索证据表、召回分布和完整片段", expanded=False):
            show_dataframe("RAG 检索证据表", rag_evidence)

            category_counts = (
                pd.DataFrame(rag_evidence)
                .groupby("知识库")
                .size()
                .reset_index(name="召回数量")
                if rag_evidence
                else pd.DataFrame(columns=["知识库", "召回数量"])
            )
            if not category_counts.empty:
                st.markdown("#### 三层知识库召回分布")
                st.bar_chart(category_counts, x="知识库", y="召回数量", use_container_width=True)

            for req_id, contexts in result["contexts"].items():
                with st.expander(f"{req_id} 的完整检索片段"):
                    for context in contexts:
                        st.markdown(
                            f"**{context['evidence_id']} | {context['title']}**  "
                            f"`{context['category']}`  "
                            f"score={context['score']}  "
                            f"reason={context['match_reason']}"
                        )
                        st.caption(f"检索查询：{context['query']}")
                        st.write(context["content"])

    with tab4:
        show_dataframe("Given-When-Then 验收标准", acs)

    with tab5:
        show_dataframe("测试用例", cases)

    with tab6:
        st.info("这张表用于证明每条测试用例都能追溯到原始需求、质量审计和 RAG 引用来源。")
        show_dataframe("需求-验收标准-测试用例追溯矩阵", traceability)

    st.divider()
    export_cols = st.columns(2)
    with export_cols[0]:
        st.download_button(
            "下载 Excel",
            data=to_excel_bytes(requirements, audits, acs, cases, traceability, rag_evidence),
            file_name="ra_rag_requirement_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    with export_cols[1]:
        markdown_report = to_markdown_report(requirements, audits, acs, cases, traceability, rag_evidence)
        st.download_button(
            "下载 Markdown",
            data=markdown_report.encode("utf-8"),
            file_name="ra_rag_requirement_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
