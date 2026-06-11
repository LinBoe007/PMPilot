from __future__ import annotations

import itertools
from typing import Any

from docx import Document

from .javaee_prd_catalog import enrich_javaee_prd
from .javaee_case_importer import (
    DESKTOP_PM_DIR,
    DOCX_NAME,
    PROJECT_NAME as JAVAEE_PROJECT_NAME,
    build_prd,
    extract_team_rows,
    extract_use_cases,
)
from .storage import connect, init_db, json_dump, now_iso


KNOWLEDGE_CASE_TARGET = 100
MEMBER_HISTORY_TARGET = 96

PROJECTS = [
    (JAVAEE_PROJECT_NAME, "平台默认展示案例：在线考试系统，覆盖题库、组卷、考试、监考、阅卷、报表和质量管理。"),
    ("校园空间预约系统", "面向学生和教师的教室、会议室、实验室预约平台"),
    ("图书馆座位预约系统", "支持座位预约、签到、违约统计和高峰期调度"),
    ("报表与权限管理系统", "统一报表导出、角色权限、审计日志和数据看板"),
]

MEMBERS = [
    ("M001", "张晨", "后端工程师", ["接口设计", "权限认证", "数据库", "幂等", "性能优化"], "高级", 28, 12, 91),
    ("M002", "李妍", "前端工程师", ["Vue", "表单交互", "数据看板", "可视化", "错误提示"], "中级", 26, 10, 86),
    ("M003", "王浩", "测试工程师", ["自动化测试", "越权测试", "接口测试", "回归测试", "边界场景"], "高级", 30, 14, 93),
    ("M004", "赵宁", "产品经理", ["需求澄清", "验收标准", "流程设计", "范围控制"], "高级", 24, 9, 88),
    ("M005", "陈宇", "技术负责人", ["架构设计", "性能风险", "数据一致性", "安全评审"], "专家", 22, 11, 95),
    ("M006", "周琳", "后端工程师", ["报表导出", "任务调度", "缓存", "数据聚合"], "中级", 26, 8, 84),
    ("M007", "孙悦", "测试工程师", ["性能测试", "兼容性测试", "验收测试", "缺陷分析"], "中级", 28, 13, 87),
    ("M008", "何然", "前端工程师", ["移动端适配", "Kanban", "状态流转", "无障碍"], "初级", 24, 6, 78),
]

CASE_TEMPLATES = [
    ("历史需求", "在线考试认证", "三角色登录与 JWT 权限拦截", "学生、教师、管理员三类角色需要在登录、菜单、接口和数据范围上形成清晰权限边界。", "高", ["登录页面", "权限拦截", "后台管理"], 42, "在线考试项目中权限边界不清会导致学生越权查看试卷或成绩。", "先冻结角色权限矩阵，再补充 JWT 过期、滑块失败和越权访问测试。", ["在线考试", "权限", "JWT", "滑块验证"]),
    ("历史需求", "题库管理", "多题型题库维护与导入", "题库需要支持选择题、填空题、简答题、编程题、富文本、图片和公式材料。", "中", ["题库维护", "Excel导入", "富文本编辑"], 30, "历史项目因题型字段未统一导致导入模板和前端渲染返工。", "先定义题型元数据和导入校验规则，再生成测试数据与边界用例。", ["在线考试", "题库", "导入", "富文本"]),
    ("历史变更", "智能组卷", "按知识点和难度组卷规则扩展", "智能组卷新增知识点、难度、题型比例和分值约束，会影响后端算法、试卷预览和验收规则。", "高", ["组卷算法", "试卷预览", "题库查询"], 36, "组卷规则变更容易导致试卷分值不一致或题型比例不满足要求。", "将组卷规则写成可配置约束，并补充随机组卷一致性测试。", ["在线考试", "组卷", "算法", "规则"]),
    ("风险案例", "实时监考", "LiveKit 监考链路稳定性", "实时监考涉及房间创建、Token 签发、摄像头状态、切屏告警、断线重连和监考大屏。", "高", ["LiveKit服务", "监考大屏", "防作弊事件"], 48, "实时音视频链路对网络和服务状态敏感，演示时容易出现不可控异常。", "增加预检、断线重连、Token 过期和摄像头异常测试。", ["在线考试", "LiveKit", "监考", "防作弊"]),
    ("测试资产", "考试流程", "学生端完整考试验收流程", "完整流程验收应覆盖登录、进入考试、答题暂存、提交试卷、查看成绩和异常提示。", "中", ["学生端", "考试页面", "成绩查询"], 24, "缺少主流程回归准入时，前后端联调问题容易在演示现场暴露。", "将学生端考试主流程纳入质量验收中心并保存截图。", ["在线考试", "完整流程", "质量"]),
    ("风险案例", "成绩阅卷", "客观题自动阅卷与主观题批改口径", "成绩统计需要统一客观题、主观题、迟交、补交、缺考和异常提交的口径。", "高", ["阅卷服务", "成绩统计", "错题分析"], 38, "历史项目中统计口径不一致导致成绩报表和学情分析结果冲突。", "先确认指标字典，再补充成绩边界值和重复提交测试。", ["在线考试", "成绩", "阅卷", "报表"]),
    ("成本偏差", "云资源与监考服务", "监考并发资源预算偏差", "在线监考高峰期会同时消耗音视频、对象存储、日志和数据库资源，需要提前估算容量。", "中", ["LiveKit", "对象存储", "日志服务"], 22, "历史压测环境未及时释放，导致云资源费用超出预算。", "建立监考并发容量模型、压测窗口和资源自动释放规则。", ["在线考试", "成本", "并发", "云资源"]),
    ("人员派工", "团队协作", "监考与权限模块负责人匹配", "监考、权限、题库导入等高风险模块应优先分配给有相似历史经验的成员。", "中", ["团队派工", "权限模块", "监考模块"], 18, "历史项目由低经验成员独立承担权限重构，造成返工和测试延期。", "AI 推荐后由 PM 审核技能、负载、质量分和备选负责人。", ["在线考试", "派工", "技能", "负载"]),
    ("历史需求", "权限与认证", "角色权限矩阵补全", "登录、认证、权限和角色边界必须形成权限矩阵，否则开发阶段容易出现越权路径遗漏。", "高", ["登录认证", "预约接口", "后台审核"], 38, "历史上同类需求因缺少角色矩阵导致 6 条越权缺陷。", "先冻结权限矩阵，再补充越权测试和审计日志验收标准。", ["权限", "安全", "越权"]),
    ("历史变更", "教室预约", "预约筛选条件扩展", "新增按教学楼、容量、设备类型筛选会影响前端查询、后端索引和测试数据准备。", "中", ["预约页面", "查询接口", "数据库索引"], 24, "筛选条件增加后，历史项目出现查询性能下降。", "同步评审索引方案，补充组合筛选和空结果测试。", ["查询", "性能", "筛选"]),
    ("历史缺陷", "报表导出", "大数据量导出超时", "导出任务如果同步执行，超过 5 万行时容易超时并造成重复提交。", "高", ["报表导出", "任务队列", "通知中心"], 46, "历史缺陷根因是缺少异步任务和进度状态。", "采用异步导出，定义最大行数、超时策略和失败重试。", ["导出", "超时", "异步"]),
    ("测试资产", "通知提醒", "实时提醒回归范围", "提醒类需求需要覆盖成功通知、失败重试、重复消息、离线补偿和用户关闭提醒。", "中", ["通知服务", "消息队列", "用户设置"], 18, "历史项目遗漏离线补偿导致用户未收到审批结果。", "增加通知幂等键和离线补偿测试。", ["实时", "通知", "幂等"]),
    ("风险案例", "数据看板", "指标口径不一致", "统计看板需明确数据来源、刷新频率、时间范围和权限过滤规则。", "高", ["数据统计", "看板", "权限过滤"], 34, "历史报表项目因口径不一致返工两周。", "先确认指标字典，再开发看板和导出逻辑。", ["数据", "指标", "一致性"]),
    ("会议纪要", "项目管理", "变更控制会记录", "高影响变更进入 CCB 前，需要列出影响模块、返工工时、风险、测试回归范围和上线窗口。", "中", ["项目计划", "测试回归", "发布管理"], 12, "未走变更控制会时，历史项目出现排期承诺失真。", "PM 组织产品、技术、测试共同确认变更审批结论。", ["变更", "CCB", "审批"]),
    ("进度偏差", "项目计划", "接口联调延期复盘", "后端接口契约未冻结会导致前端联调等待，进而压缩系统测试窗口。", "高", ["接口契约", "前端联调", "系统测试"], 32, "历史项目联调延期 4 天，根因是接口字段和错误码反复变化。", "在迭代计划中设置接口冻结点，未冻结接口不得进入联调排期。", ["进度", "联调", "接口"]),
    ("成本偏差", "成本预算", "云资源压测费用超支", "性能压测如果没有资源上限、压测窗口和数据清理策略，容易造成云资源费用超预算。", "中", ["性能压测", "云资源", "预算控制"], 20, "历史项目压测环境未及时释放，单周云资源成本超出预算 18%。", "建立压测资源申请、自动释放和费用预警规则。", ["成本", "压测", "预算"]),
    ("人员派工", "团队协作", "高风险任务负责人调整", "权限、数据一致性和报表导出任务应优先分配给有相似经验且当前负载较低的成员。", "中", ["任务分配", "权限模块", "报表模块"], 16, "历史项目中低经验成员独立承担权限重构，返工影响测试计划。", "AI 推荐后由 PM 审核负载、技能匹配和备选负责人。", ["派工", "负载", "技能"]),
    ("质量复盘", "质量保证", "自动化测试准入缺失", "核心流程如果缺少自动化冒烟和回归准入，容易在需求变更后出现旧功能回退。", "高", ["自动化测试", "冒烟测试", "回归测试"], 28, "历史项目因未覆盖登录和审批主流程，发布后出现阻断缺陷。", "将核心流程加入 CI 准入，变更需求必须补充回归测试范围。", ["质量", "自动化", "回归"]),
]


def build_default_javaee_prd() -> str:
    source = DESKTOP_PM_DIR / DOCX_NAME
    if not source.exists():
        candidates = list(DESKTOP_PM_DIR.glob("JavaEE*.docx"))
        if candidates:
            source = candidates[0]
    if source.exists():
        doc = Document(str(source))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        return build_prd(paragraphs, extract_use_cases(doc), extract_team_rows(doc))
    return enrich_javaee_prd(f"""# {JAVAEE_PROJECT_NAME} PRD 摘要

## 一、项目背景
本项目面向高校、培训机构和企业招聘场景，建设支持题库管理、在线考试、实时监考、自动阅卷和成绩分析的一体化在线考试系统。

## 二、核心需求
REQ-AUTH-001：系统应支持学生、教师、管理员三类角色登录，并通过 JWT、权限拦截和滑块验证保护关键操作。
REQ-QUESTION-001：教师应能够维护题库，支持多题型、富文本、图片材料和批量导入。
REQ-PAPER-001：系统应支持智能组卷，能够按课程、难度、题型、知识点和分值规则生成试卷。
REQ-EXAM-001：学生应能够在规定时间内进入考试、答题、暂存和提交试卷。
REQ-MONITOR-001：系统应支持 LiveKit 实时音视频监考，记录切屏、离开全屏、摄像头异常等防作弊事件。
REQ-SCORE-001：系统应支持客观题自动阅卷、主观题教师批改、成绩统计、错题分析和学习建议生成。
REQ-REPORT-001：管理员和教师应能够查看考试统计报表、学生成绩分布、系统日志和异常告警。
""")


def reset_mock_data() -> dict[str, Any]:
    init_db()
    stamp = now_iso()
    with connect() as conn:
        for table in ["assignment_overrides", "member_history", "team_members", "knowledge_cases", "projects"]:
            conn.execute(f"delete from {table}")
        conn.execute("delete from sqlite_sequence where name = 'projects'")

        javaee_prd = build_default_javaee_prd()
        for name, desc in PROJECTS:
            prd_text = javaee_prd if name == JAVAEE_PROJECT_NAME else ""
            conn.execute(
                """
                insert into projects (name, description, status, prd_text, created_at, updated_at)
                values (?, ?, '进行中', ?, ?, ?)
                """,
                (name, desc, prd_text, stamp, stamp),
            )

        for member in MEMBERS:
            conn.execute(
                """
                insert into team_members
                (member_id, name, role, skills, experience_level, weekly_capacity_hours, current_load_hours, quality_score, active)
                values (?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (member[0], member[1], member[2], json_dump(member[3]), member[4], member[5], member[6], member[7]),
            )

        case_count = 0
        for idx in range(KNOWLEDGE_CASE_TARGET):
            template = CASE_TEMPLATES[idx % len(CASE_TEMPLATES)]
            variant = idx // len(CASE_TEMPLATES) + 1
            case_id = f"CASE-{idx + 1:03d}"
            case_type, module, title, summary, impact, affected, hours, reason, action, tags = template
            is_javaee_case = "在线考试" in tags or "LiveKit" in tags or "组卷" in tags
            project = JAVAEE_PROJECT_NAME if is_javaee_case else PROJECTS[idx % len(PROJECTS)][0]
            impact_cycle = ["高", "中", "中", impact]
            impact_level = impact_cycle[idx % len(impact_cycle)]
            conn.execute(
                """
                insert into knowledge_cases
                (case_id, project_name, case_type, module, title, summary, impact_level,
                 affected_modules, rework_hours, risk_reason, recommended_action, tags, created_at)
                values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    project,
                    case_type,
                    module,
                    f"{title} #{variant}",
                    f"{summary} 本案例来自模拟历史项目 {project}，用于验证课程设计中的知识库证据增强。",
                    impact_level,
                    json_dump(affected),
                    hours + (idx % 6) * 3 + variant,
                    reason,
                    action,
                    json_dump(tags + [project[:2], module[:2], f"批次{variant}"]),
                    stamp,
                ),
            )
            case_count += 1

        histories = []
        task_types = ["权限认证", "接口设计", "报表导出", "自动化测试", "数据看板", "需求澄清", "性能优化", "越权测试"]
        modules = ["权限与认证", "预约流程", "报表导出", "通知提醒", "数据看板", "项目管理"]
        for idx, (member, task_type, module) in enumerate(itertools.islice(itertools.cycle(itertools.product(MEMBERS, task_types, modules)), MEMBER_HISTORY_TARGET)):
            member_id = member[0]
            est = 6 + (idx % 7) * 2
            actual = est + ((idx % 5) - 2)
            bug_count = 0 if idx % 4 else 1 if idx % 9 else 2
            histories.append(
                (
                    f"HIS-{idx + 1:03d}",
                    member_id,
                    PROJECTS[idx % len(PROJECTS)][0],
                    task_type,
                    module,
                    est,
                    max(actual, 3),
                    bug_count,
                    "通过" if bug_count <= 1 else "返工",
                    stamp,
                )
            )
        conn.executemany(
            """
            insert into member_history
            (history_id, member_id, project_name, task_type, module, estimated_hours,
             actual_hours, bug_count, quality_result, created_at)
            values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            histories,
        )

    return {
        "ok": True,
        "projects": len(PROJECTS),
        "knowledge_cases": case_count,
        "team_members": len(MEMBERS),
        "member_history": len(histories),
    }
