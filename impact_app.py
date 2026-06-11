import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from starlette.applications import Starlette
from starlette.responses import FileResponse, HTMLResponse, JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from src.change_analyzer import build_version_compare
from src.export_service import to_markdown_report
from src.gwt_generator import generate_gwt_batch
from src.history_retriever import (
    enhance_change_management,
    flatten_historical_evidence,
    retrieve_history_for_requirement,
)
from src.javaee_case_importer import import_javaee_case
from src.llm_client import LLMConfig, QwenLLM
from src.mock_data import reset_mock_data
from src.pm_analyzer import build_pm_analysis
from src.quality_center import (
    get_quality_run_record,
    list_quality_run_records,
    preflight_quality_environment,
    quality_screenshot_path,
    run_quality_test,
)
from src.rag_report import build_rag_evidence_rows
from src.rag_retriever import RequirementAwareRetriever
from src.requirement_refiner import refine_requirement
from src.requirement_auditor import audit_requirements
from src.requirement_extractor import extract_requirements
from src.reqeval_service import evaluate_requirement_quality, reqeval_profile
from src.storage import (
    create_project,
    ensure_default_project,
    get_project,
    init_db,
    list_assignment_overrides,
    list_knowledge_cases,
    list_member_history,
    list_projects,
    list_team_members,
    save_assignment_override,
    save_project_snapshot,
)
from src.test_case_generator import generate_test_cases_batch
from src.traceability import build_traceability_matrix, coverage_rate


load_dotenv()

BASE_DIR = Path(__file__).parent
UI_DIR = BASE_DIR / "impact_ui"
KNOWLEDGE_DIR = BASE_DIR / "data" / "knowledge"
SAMPLE_PRD = BASE_DIR / "data" / "samples" / "complex_campus_prd.md"

init_db()
ensure_default_project()


def build_llm(use_llm: bool) -> QwenLLM | None:
    api_key = os.getenv("DASHSCOPE_API_KEY", "")
    if not use_llm or not api_key or api_key == "your_qwen_api_key_here":
        return None
    return QwenLLM(
        LLMConfig(
            api_key=api_key,
            model=os.getenv("QWEN_MODEL", "qwen-plus"),
            base_url=os.getenv(
                "QWEN_BASE_URL",
                "https://dashscope.aliyuncs.com/compatible-mode/v1",
            ),
            temperature=0.2,
        )
    )


def analyze_text(text: str, use_llm: bool, max_requirements: int, project_id: int | None = None) -> dict[str, Any]:
    llm = build_llm(use_llm)
    retriever = RequirementAwareRetriever.from_knowledge_dir(KNOWLEDGE_DIR)

    requirements = extract_requirements(text, llm)[:max_requirements]
    audits = audit_requirements(requirements)

    contexts_by_req = {}
    for req in requirements:
        markdown_contexts = retriever.retrieve(req, top_k=4)
        history_contexts = retrieve_history_for_requirement(req, top_k=3)
        contexts_by_req[req["req_id"]] = markdown_contexts + history_contexts
    acceptance_criteria = generate_gwt_batch(requirements, audits, contexts_by_req, llm)
    test_cases = generate_test_cases_batch(
        requirements, acceptance_criteria, contexts_by_req, llm
    )
    traceability = build_traceability_matrix(
        requirements, audits, acceptance_criteria, test_cases, contexts_by_req
    )
    rag_evidence = build_rag_evidence_rows(contexts_by_req)
    historical_evidence = flatten_historical_evidence(contexts_by_req)
    team_members = list_team_members()
    member_history = list_member_history()
    assignment_overrides = list_assignment_overrides(project_id) if project_id else []
    pm_analysis = build_pm_analysis(
        requirements,
        audits,
        acceptance_criteria,
        test_cases,
        traceability,
        contexts_by_req,
        team_members=team_members,
        member_history=member_history,
        assignment_overrides=assignment_overrides,
    )
    markdown_report = to_markdown_report(
        requirements,
        audits,
        acceptance_criteria,
        test_cases,
        traceability,
        rag_evidence,
        pm_analysis=pm_analysis,
    )

    return {
        "requirements": requirements,
        "audits": audits,
        "contexts": contexts_by_req,
        "rag_evidence": rag_evidence,
        "historical_evidence": historical_evidence,
        "acceptance_criteria": acceptance_criteria,
        "test_cases": test_cases,
        "traceability": traceability,
        "summary": build_summary(requirements, audits, acceptance_criteria, test_cases, rag_evidence, traceability),
        **pm_analysis,
        "markdown_report": markdown_report,
        "llm_mode": "qwen" if llm else "local-fallback",
        "reqeval_profile": reqeval_profile(bool(llm)),
        "project": get_project(project_id) if project_id else None,
    }


def build_summary(
    requirements: list[dict[str, Any]],
    audits: list[dict[str, Any]],
    acceptance_criteria: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    rag_evidence: list[dict[str, Any]],
    traceability: list[dict[str, Any]],
) -> dict[str, Any]:
    issue_count = sum(
        0 if audit.get("issues") == ["未发现明显问题"] else len(audit.get("issues", []))
        for audit in audits
    )
    avg_score = round(
        sum(float(audit.get("audit_score", 0) or 0) for audit in audits) / len(audits),
        1,
    ) if audits else 0
    high_risk = sum(1 for audit in audits if audit.get("risk_level") == "高")
    medium_risk = sum(1 for audit in audits if audit.get("risk_level") == "中")
    return {
        "requirements": len(requirements),
        "issues": issue_count,
        "average_score": avg_score,
        "risk_requirements": high_risk + medium_risk,
        "acceptance_criteria": len(acceptance_criteria),
        "test_cases": len(test_cases),
        "rag_evidence": len(rag_evidence),
        "coverage_rate": round(coverage_rate(traceability) * 100),
    }


async def index(_request):
    return HTMLResponse((UI_DIR / "index.html").read_text(encoding="utf-8"))


async def sample(_request):
    return JSONResponse({"text": SAMPLE_PRD.read_text(encoding="utf-8")})


async def health(_request):
    api_key = os.getenv("DASHSCOPE_API_KEY", "")
    return JSONResponse(
        {
            "ok": True,
            "qwen_configured": bool(api_key and api_key != "your_qwen_api_key_here"),
            "model": os.getenv("QWEN_MODEL", "qwen-plus"),
        }
    )


async def projects(_request):
    return JSONResponse({"projects": list_projects(), "current_project": ensure_default_project()})


async def project_detail(_request):
    project_id = int(_request.path_params["project_id"])
    project = get_project(project_id)
    if not project:
        return JSONResponse({"error": "项目不存在"}, status_code=404)
    return JSONResponse(project)


async def create_project_api(request):
    payload = await request.json()
    name = str(payload.get("name", "")).strip() or "新建项目"
    description = str(payload.get("description", "")).strip()
    return JSONResponse(create_project(name, description))


async def project_snapshot(request):
    project_id = int(request.path_params["project_id"])
    if not get_project(project_id):
        return JSONResponse({"error": "项目不存在"}, status_code=404)
    payload = await request.json()
    return JSONResponse(save_project_snapshot(project_id, payload))


async def mock_data_reset(_request):
    result = reset_mock_data()
    return JSONResponse({**result, "projects_list": list_projects()})


async def team(_request):
    return JSONResponse(
        {
            "members": list_team_members(),
            "member_history": list_member_history(),
        }
    )


async def knowledge_cases(_request):
    return JSONResponse({"cases": list_knowledge_cases()})


async def import_javaee_case_api(_request):
    try:
        result = import_javaee_case()
        response = dict(result)
        response.pop("prd_text", None)
        return JSONResponse({**response, "projects": list_projects()})
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)


async def assignment_override(request):
    payload = await request.json()
    project_id = int(payload.get("project_id", 0) or 0)
    if not project_id:
        return JSONResponse({"error": "缺少 project_id"}, status_code=400)
    return JSONResponse(save_assignment_override(project_id, payload))


async def analyze(request):
    try:
        payload = await request.json()
        text = str(payload.get("text", "")).strip()
        use_llm = bool(payload.get("use_llm", True))
        project_id = int(payload.get("project_id", 0) or 0) or None
        max_requirements = int(payload.get("max_requirements", 40))
        max_requirements = max(1, min(max_requirements, 40))
        if not text:
            return JSONResponse({"error": "需求文档不能为空"}, status_code=400)
        result = analyze_text(text, use_llm, max_requirements, project_id=project_id)
        if project_id:
            save_project_snapshot(project_id, {"prd_text": text, "analysis": result})
        return JSONResponse(result)
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)


async def compare(request):
    try:
        payload = await request.json()
        old_text = str(payload.get("old_text", "")).strip()
        new_text = str(payload.get("new_text", "")).strip()
        use_llm = bool(payload.get("use_llm", False))
        project_id = int(payload.get("project_id", 0) or 0) or None
        max_requirements = int(payload.get("max_requirements", 10))
        max_requirements = max(1, min(max_requirements, 30))
        if not old_text or not new_text:
            return JSONResponse({"error": "旧版和新版 PRD 均不能为空"}, status_code=400)

        llm = build_llm(use_llm)
        old_requirements = extract_requirements(old_text, llm)[:max_requirements]
        new_requirements = extract_requirements(new_text, llm)[:max_requirements]
        version_compare = enhance_change_management(build_version_compare(old_requirements, new_requirements))
        compare_result = {
            "old_requirements": old_requirements,
            "new_requirements": new_requirements,
            "version_compare": version_compare,
            "llm_mode": "qwen" if llm else "local-fallback",
        }
        if project_id:
            save_project_snapshot(project_id, {"compare": compare_result})
        return JSONResponse(
            compare_result
        )
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)


async def refine(request):
    try:
        payload = await request.json()
        requirement = payload.get("requirement") or {}
        question = str(payload.get("question", "")).strip()
        answer = str(payload.get("answer", "")).strip()
        contexts = payload.get("contexts") or []
        use_llm = bool(payload.get("use_llm", True))
        if not isinstance(requirement, dict) or not requirement.get("content"):
            return JSONResponse({"error": "需求内容不能为空"}, status_code=400)
        if not answer:
            return JSONResponse({"error": "请先填写业务方/PM 的澄清回答"}, status_code=400)

        llm = build_llm(use_llm)
        return JSONResponse(refine_requirement(requirement, question, answer, contexts, llm))
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)


async def reqeval_evaluate(request):
    try:
        payload = await request.json()
        requirement = payload.get("requirement") or {}
        project_context = str(payload.get("project_context", "")).strip()
        contexts = payload.get("contexts") or []
        use_llm = bool(payload.get("use_llm", True))
        if not isinstance(requirement, dict) or not requirement.get("content"):
            return JSONResponse({"error": "需求内容不能为空"}, status_code=400)
        if not isinstance(contexts, list):
            contexts = []

        llm = build_llm(use_llm)
        return JSONResponse(
            evaluate_requirement_quality(
                requirement,
                project_context=project_context,
                contexts=contexts,
                llm=llm,
            )
        )
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)


async def quality_preflight(_request):
    return JSONResponse(preflight_quality_environment())


async def quality_run(request):
    try:
        payload = await request.json()
        project_id = int(payload.get("project_id", 0) or 0)
        if not project_id:
            project_id = int(ensure_default_project()["project_id"])
        test_type = str(payload.get("test_type", "e2e-login")).strip() or "e2e-login"
        scenario = str(payload.get("scenario", "")).strip()
        instruction = str(payload.get("instruction", "")).strip()
        return JSONResponse(
            run_quality_test(project_id, test_type, scenario=scenario, instruction=instruction)
        )
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)


async def quality_runs(request):
    project_id = int(request.query_params.get("project_id", 0) or 0) or None
    limit = int(request.query_params.get("limit", 20) or 20)
    limit = max(1, min(limit, 100))
    return JSONResponse({"runs": list_quality_run_records(project_id=project_id, limit=limit)})


async def quality_run_detail(request):
    run_id = int(request.path_params["run_id"])
    row = get_quality_run_record(run_id)
    if not row:
        return JSONResponse({"error": "测试记录不存在"}, status_code=404)
    return JSONResponse(row)


async def quality_screenshot(request):
    path = quality_screenshot_path(request.path_params["filename"])
    if not path:
        return JSONResponse({"error": "截图不存在"}, status_code=404)
    return FileResponse(path)


async def favicon(_request):
    return FileResponse(UI_DIR / "favicon.svg")


routes = [
    Route("/", index),
    Route("/api/sample", sample),
    Route("/api/health", health),
    Route("/api/projects", projects),
    Route("/api/projects/create", create_project_api, methods=["POST"]),
    Route("/api/projects/{project_id:int}", project_detail),
    Route("/api/projects/{project_id:int}/snapshot", project_snapshot, methods=["POST"]),
    Route("/api/mock-data/reset", mock_data_reset, methods=["POST"]),
    Route("/api/team", team),
    Route("/api/knowledge-cases", knowledge_cases),
    Route("/api/cases/javaee/import", import_javaee_case_api, methods=["POST"]),
    Route("/api/assignments/override", assignment_override, methods=["POST"]),
    Route("/api/analyze", analyze, methods=["POST"]),
    Route("/api/compare", compare, methods=["POST"]),
    Route("/api/refine", refine, methods=["POST"]),
    Route("/api/reqeval/evaluate", reqeval_evaluate, methods=["POST"]),
    Route("/api/quality/preflight", quality_preflight),
    Route("/api/quality/run", quality_run, methods=["POST"]),
    Route("/api/quality/runs", quality_runs),
    Route("/api/quality/run/{run_id:int}", quality_run_detail),
    Route("/api/quality/screenshots/{filename}", quality_screenshot),
    Route("/favicon.svg", favicon),
    Mount("/assets", app=StaticFiles(directory=UI_DIR), name="assets"),
]

app = Starlette(debug=True, routes=routes)
