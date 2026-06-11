from __future__ import annotations

from pathlib import Path
from typing import Any

from docx import Document

from .javaee_prd_catalog import enrich_javaee_prd
from .storage import (
    now_iso,
    save_project_snapshot,
    upsert_knowledge_case,
    upsert_project_by_name,
)


PROJECT_NAME = "智考云-新一代教考分离在线考试系统"
DESKTOP_PM_DIR = Path(r"C:\Users\1\Desktop\软件项目管理")
DOCX_NAME = "JavaEE课程设计报告终稿.docx"


def import_javaee_case(docx_path: str | None = None) -> dict[str, Any]:
    source = Path(docx_path) if docx_path else DESKTOP_PM_DIR / DOCX_NAME
    if not source.exists():
        candidates = list(DESKTOP_PM_DIR.glob("JavaEE*.docx"))
        if candidates:
            source = candidates[0]
    if not source.exists():
        raise FileNotFoundError(f"未找到 JavaEE 课程设计报告：{source}")

    doc = Document(str(source))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    use_cases = extract_use_cases(doc)
    team_rows = extract_team_rows(doc)
    prd_text = build_prd(paragraphs, use_cases, team_rows)

    project = upsert_project_by_name(
        PROJECT_NAME,
        "从 JavaEE 课程设计报告导入的在线考试系统案例，包含需求、测试、风险和团队分工过程资产。",
        prd_text=prd_text,
    )
    save_project_snapshot(int(project["project_id"]), {"prd_text": prd_text})

    cases = build_cases(paragraphs, use_cases, team_rows)
    for case in cases:
        upsert_knowledge_case(case)

    return {
        "ok": True,
        "source": str(source),
        "project": project,
        "prd_text": prd_text,
        "cases_imported": len(cases),
        "use_cases": len(use_cases),
        "team_members": len(team_rows),
    }


def extract_use_cases(doc: Document) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for table in doc.tables:
        if len(table.rows) < 2 or len(table.columns) != 1:
            continue
        title = table.rows[0].cells[0].text.strip()
        if not title.startswith("用例"):
            continue
        desc = table.rows[1].cells[0].text.strip().replace("\n", "；")
        flow = table.rows[2].cells[0].text.strip().replace("\n", "；") if len(table.rows) > 2 else ""
        rows.append({"title": title, "description": desc, "flow": flow})
    return rows[:18]


def extract_team_rows(doc: Document) -> list[dict[str, str]]:
    if not doc.tables:
        return []
    table = doc.tables[0]
    rows: list[dict[str, str]] = []
    for row in table.rows[1:]:
        cells = [cell.text.strip().replace("\n", "；") for cell in row.cells]
        if len(cells) >= 3 and cells[0]:
            rows.append({"name": cells[0], "work": cells[1], "contribution": cells[2]})
    return rows[:8]


def find_text(paragraphs: list[str], keyword: str, limit: int = 4) -> str:
    hits = [item for item in paragraphs if keyword in item and len(item) > 24]
    if not hits:
        return ""
    return " ".join(hits[:limit])[:900]


def build_prd(paragraphs: list[str], use_cases: list[dict[str, str]], team_rows: list[dict[str, str]]) -> str:
    background = find_text(paragraphs, "在线考试", 5)
    business = find_text(paragraphs, "业务场景", 4) or find_text(paragraphs, "核心业务流程", 4)
    technology = "Spring Boot、Vue 3、MyBatis、MySQL、Redis、LiveKit、JWT、Element Plus、微信小程序、AI 分析服务。"
    team = "；".join(f"{row['name']}：{row['work'][:90]}" for row in team_rows[:5])
    case_lines = []
    for index, item in enumerate(use_cases[:10], 1):
        case_lines.append(f"REQ-CASE-{index:03d}：{item['title']}。{item['description']}。{item['flow']}")

    requirements = "\n".join(case_lines)
    return enrich_javaee_prd(f"""# {PROJECT_NAME} PRD 摘要

## 一、项目背景
{background or "本项目面向高校、培训机构、企业招聘与在线教育平台，建设支持题库管理、在线考试、实时监考、自动阅卷和成绩分析的一体化在线考试系统。"}

## 二、业务范围
{business or "教师端进行题库管理和试卷编制，管理员安排考试并分配考生，考生在规定时间内参加考试，系统实时监控考试过程并完成成绩统计分析。"}

## 三、技术架构
系统采用前后端分离架构，技术栈包括：{technology}

## 四、核心需求
REQ-AUTH-001：系统应支持学生、教师、管理员三类角色登录，并通过 JWT、权限拦截和滑块验证保护关键操作。
REQ-QUESTION-001：教师应能够维护题库，支持选择题、填空题、简答题、编程题等多题型，并支持富文本、LaTeX 公式和图片材料。
REQ-PAPER-001：系统应支持智能组卷，能够按课程、难度、题型、知识点和分值规则生成试卷。
REQ-EXAM-001：学生应能够在规定时间内进入考试、答题、暂存和提交试卷，系统应记录答题过程和提交状态。
REQ-MONITOR-001：系统应支持 LiveKit 实时音视频监考，记录切屏、离开全屏、摄像头异常等防作弊事件。
REQ-SCORE-001：系统应支持客观题自动阅卷、主观题教师批改、成绩统计、错题分析和学习建议生成。
REQ-REPORT-001：管理员和教师应能够查看考试统计报表、学生成绩分布、系统日志和异常告警。
{requirements}

## 五、质量与测试关注点
系统需要重点验证多角色权限、登录滑块、人脸/监考链路、在线考试生命周期、题库导入导出、成绩统计、接口越权、并发考试和异常恢复。

## 六、团队分工摘要
{team or "团队按项目经理、后端开发、前端开发、AI能力、测试工程师等角色分工协作。"}
""")


def build_cases(
    paragraphs: list[str],
    use_cases: list[dict[str, str]],
    team_rows: list[dict[str, str]],
) -> list[dict[str, Any]]:
    stamp = now_iso()
    base_cases = [
        {
            "case_id": "JAVAEE-REQ-AUTH-001",
            "case_type": "历史需求",
            "module": "用户认证与权限",
            "title": "多角色登录、JWT鉴权与滑块验证",
            "summary": "在线考试系统包含学生、教师、管理员三类角色，登录链路需要覆盖角色选择、账号密码、滑块验证、JWT签发和权限拦截。",
            "impact_level": "高",
            "affected_modules": ["登录页面", "权限拦截", "后端认证", "测试自动化"],
            "rework_hours": 42,
            "risk_reason": "若权限边界不清，容易出现越权访问、考试数据泄露和错误角色进入后台。",
            "recommended_action": "冻结角色权限矩阵，补充越权测试、滑块失败测试和 JWT 过期测试。",
            "tags": ["权限", "JWT", "滑块验证", "在线考试"],
        },
        {
            "case_id": "JAVAEE-RISK-MONITOR-001",
            "case_type": "风险案例",
            "module": "实时监考",
            "title": "LiveKit 实时音视频监考链路",
            "summary": "系统通过 LiveKit 进行实时监考，需要处理房间创建、Token签发、摄像头状态、切屏告警和网络波动。",
            "impact_level": "高",
            "affected_modules": ["监考房间", "实时视频", "异常告警", "考试安全"],
            "rework_hours": 48,
            "risk_reason": "监考链路依赖实时通信服务，网络波动或 Token 失效会影响考试公平性。",
            "recommended_action": "增加监考服务健康检查、断线重连测试和防作弊事件回归用例。",
            "tags": ["LiveKit", "实时监考", "防作弊", "高风险"],
        },
        {
            "case_id": "JAVAEE-TEST-FLOW-001",
            "case_type": "测试资产",
            "module": "质量验收",
            "title": "多角色完整流程验收",
            "summary": "历史项目对管理员、教师、学生登录、考试发布、在线答题和成绩查询进行完整流程验证。",
            "impact_level": "中",
            "affected_modules": ["登录流程", "在线考试", "成绩统计", "前后端联调"],
            "rework_hours": 26,
            "risk_reason": "缺少完整流程验收时，前后端接口、滑块验证和页面跳转问题容易在演示阶段暴露。",
            "recommended_action": "将核心业务流程纳入质量验收中心，保存验收记录和截图。",
            "tags": ["完整流程", "质量保证", "验收记录"],
        },
        {
            "case_id": "JAVAEE-RISK-DATA-001",
            "case_type": "风险案例",
            "module": "成绩与报表",
            "title": "成绩统计口径与错题分析一致性",
            "summary": "系统包含自动阅卷、主观题批改、成绩分布、错题分析和个性化建议，统计口径必须保持一致。",
            "impact_level": "高",
            "affected_modules": ["成绩服务", "错题分析", "数据报表", "AI建议"],
            "rework_hours": 36,
            "risk_reason": "若客观题、主观题和补交状态口径不一致，会导致成绩统计和学情分析错误。",
            "recommended_action": "先确认指标字典，再补充成绩边界值、重复提交和迟交场景测试。",
            "tags": ["成绩统计", "数据一致性", "AI分析", "报表"],
        },
    ]
    for case in base_cases:
        case["project_name"] = PROJECT_NAME
        case["created_at"] = stamp

    use_case_cases: list[dict[str, Any]] = []
    for index, item in enumerate(use_cases[:10], 1):
        use_case_cases.append(
            {
                "case_id": f"JAVAEE-USECASE-{index:03d}",
                "project_name": PROJECT_NAME,
                "case_type": "历史需求",
                "module": "业务用例",
                "title": item["title"][:80],
                "summary": f"{item['description']} {item['flow']}"[:520],
                "impact_level": "中",
                "affected_modules": ["前端页面", "后端接口", "验收标准", "测试用例"],
                "rework_hours": 12 + index,
                "risk_reason": "业务流程需要明确前置条件、主流程、异常流程和验收口径。",
                "recommended_action": "将用例拆解为验收标准，并补充异常场景回归验收。",
                "tags": ["业务用例", "在线考试", "需求分析"],
                "created_at": stamp,
            }
        )

    team_case = {
        "case_id": "JAVAEE-MEETING-TEAM-001",
        "project_name": PROJECT_NAME,
        "case_type": "会议纪要",
        "module": "团队分工",
        "title": "JavaEE 在线考试系统团队分工记录",
        "summary": "；".join(f"{row['name']}负责{row['work'][:80]}" for row in team_rows[:6]),
        "impact_level": "中",
        "affected_modules": ["项目计划", "团队派工", "质量保证"],
        "rework_hours": 10,
        "risk_reason": "团队分工若与成员能力不匹配，会影响关键模块交付质量。",
        "recommended_action": "结合历史绩效和技能画像进行 AI 派工，再由 PM 确认。",
        "tags": ["团队管理", "人员派工", "项目管理"],
        "created_at": stamp,
    }
    return base_cases + use_case_cases + [team_case]
