from __future__ import annotations

import shutil
from pathlib import Path


REPORT_DIR_NAME = "final_report_ra_rag_pm"
TEX_NAME = "report.tex"
APPENDIX_RECORD_COUNT = 0


def escape_latex(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(ch, ch) for ch in text)


def api_path_cell(path: str) -> str:
    return r"\texttt{" + escape_latex(path).replace("/", r"/\allowbreak{}") + "}"


def para(text: str) -> str:
    return escape_latex(text) + r"\par" + "\n"


def itemize(items: list[str]) -> str:
    lines = [r"\begin{itemize}"]
    lines.extend(r"\item " + escape_latex(item) for item in items)
    lines.append(r"\end{itemize}")
    return "\n".join(lines) + "\n"


def section(title: str) -> str:
    return rf"\section{{{escape_latex(title)}}}" + "\n"


def appendix_section(title: str) -> str:
    escaped = escape_latex(title)
    return rf"\section*{{{escaped}}}" + "\n" + rf"\addcontentsline{{toc}}{{section}}{{{escaped}}}" + "\n"


def subsection(title: str) -> str:
    return rf"\subsection{{{escape_latex(title)}}}" + "\n"


def management_table() -> str:
    rows = [
        ("范围控制", "识别模糊词、边界不清和验收缺失", "需求必须可量化、可验证、可追溯"),
        ("进度控制", "根据WBS和甘特图跟踪阶段进展", "关键里程碑有责任人和交付物"),
        ("质量控制", "规则审计、决策依据、验收标准和测试用例联动", "需求到测试形成闭环"),
        ("风险控制", "使用概率影响矩阵和缓解措施", "高风险项有应对策略和监控动作"),
    ]
    body = [
        r"\begin{longtable}{p{0.23\textwidth}p{0.34\textwidth}p{0.31\textwidth}}",
        r"\toprule",
        r"管理项 & 主要内容 & 评价标准\\",
        r"\midrule",
    ]
    body.extend(
        f"{escape_latex(a)} & {escape_latex(b)} & {escape_latex(c)}\\\\"
        for a, b, c in rows
    )
    body.extend([r"\bottomrule", r"\end{longtable}"])
    return "\n".join(body) + "\n"


def collaboration_table() -> str:
    rows = [
        ("需求版本对比", "旧版PRD与新版PRD", "新增、删除、修改、返工工时和受影响交付物"),
        ("评审闭环Kanban", "需求审计、风险等级、澄清问题", "待评审、待澄清、已补全、已生成产物、PM已确认"),
        ("澄清问题补全", "PM或业务方回答", "补全后的需求文本和量化验收边界"),
        ("可编辑交付物", "系统生成的验收标准、测试用例、任务、风险", "PM修订稿、确认状态和导出报告内容"),
    ]
    body = [
        r"\begin{longtable}{p{0.22\textwidth}p{0.30\textwidth}p{0.36\textwidth}}",
        r"\toprule",
        r"协同功能 & 输入 & 输出\\",
        r"\midrule",
    ]
    body.extend(
        f"{escape_latex(a)} & {escape_latex(b)} & {escape_latex(c)}\\\\"
        for a, b, c in rows
    )
    body.extend([r"\bottomrule", r"\end{longtable}"])
    return "\n".join(body) + "\n"


SECTION_PLAN = [
    ("项目概述与建设目标", ["行业背景", "课程设计目标", "项目痛点分析", "建设价值"]),
    (
        "项目范围、组织与管理方法",
        ["范围边界与本期交付", "非功能与排除范围", "团队组织结构", "项目经理负责制", "角色职责与协作机制"],
    ),
    (
        "需求分析与组织过程资产",
        ["需求输入与抽取", "组织过程资产设计", "需求质量审计", "验收标准与测试追溯", "历史知识库与多项目工作区"],
    ),
    (
        "系统架构与功能实现",
        ["总体架构", "后端模块设计", "前端交互与信息层级", "数据流与项目快照", "PM确认与可编辑交付物"],
    ),
    (
        "计划、进度、成本与资源管理",
        [
            "WBS与阶段计划",
            "进度估算与里程碑",
            "成本估算与预算控制",
            "资源配置与成员画像",
            "派工评分与PM覆盖",
            "计划监控指标",
        ],
    ),
    (
        "质量保证、测试与验收",
        ["质量目标与审计规则", "测试覆盖与验收标准", "质量评审机制", "系统与接口验收", "报告提交验收"],
    ),
    (
        "风险、沟通与变更控制",
        ["干系人识别与期望管理", "沟通渠道与会议机制", "风险识别与风险矩阵", "版本对比与影响范围", "返工估算与变更决策"],
    ),
    (
        "实施过程、界面展示与PM闭环",
        ["PM行动中心", "评审闭环Kanban", "澄清问题补全", "版本对比界面", "可编辑交付物与PM导出", "度量指标与执行记录"],
    ),
    (
        "数据、部署与后期升级",
        ["运行环境与启动步骤", "示例数据与PRD样例", "知识库与历史案例", "模型算法现状", "后期升级路线"],
    ),
    ("项目总结", ["成果总结", "创新点总结", "不足分析", "后续计划"]),
]


SECTION_INTROS = {
    "项目背景与建设意义": [
        "本报告以智考云在线考试系统为业务背景，以项目经理工作台为课程设计成果。报告正文不只说明系统功能，还按照软件项目管理课程的知识体系，展开范围、进度、成本、质量、风险、沟通、变更和验收等管理活动。",
        "项目的核心目标是把PRD从静态文档转化为可评审、可排期、可验收、可追踪的项目资产。项目经理可以在工作台中看到需求质量、风险状态、任务拆解、团队派工和质量验收结果，从而形成完整管理闭环。",
    ],
    "项目范围定义与需求边界": [
        "范围管理是本项目报告的主线之一。由于课程设计时间有限，系统必须明确哪些能力属于本期交付，哪些能力仅作为后续升级方向，否则容易把演示平台写成无法落地的大而全系统。",
        "本期范围围绕项目经理实际需要展开：输入PRD、识别需求问题、形成验收标准、拆解任务、评估变更、安排资源、跟踪质量，并导出报告。企业级权限、多租户协作和真实第三方系统集成放入后期规划。",
    ],
    "项目组织结构与角色职责": [
        "项目采用小组负责制。林博逸负责项目统筹与核心实现，杨念念、厉仁杰参与需求整理、质量验收、报告材料和演示准备。报告中的职责划分按照课程项目规模设计，强调每个角色的管理责任和交付物。",
        "在实际推进中，项目经理不仅负责写计划，还需要把需求、开发、测试和文档连接起来。因此系统中特意保留PM修订、PM确认和派工覆盖能力，体现项目经理对最终交付质量负责。",
    ],
    "质量保证计划": [
        "质量保证计划是报告需要重点展开的章节。智考云案例包含登录、题库、组卷、考试、监考、阅卷、报表等多模块需求，若只在最后测试阶段发现问题，会造成较高返工成本。",
        "本项目把质量控制前移到需求输入阶段：先审计需求是否清晰，再生成验收标准和测试用例，最后进入质量验收中心进行阻塞项检查。这种设计更符合项目经理在真实项目中控制质量和进度的方式。",
    ],
    "实施过程与监控": [
        "实施过程不是简单展示界面，而是说明项目如何从需求评审进入计划、派工、质量验收和交付确认。工作台中的Kanban、行动中心和可编辑交付物共同构成项目执行过程记录。",
        "报告将这些过程作为正文内容展开，而不是全部堆到附录。这样可以更清楚地说明项目经理如何通过系统持续监控范围、进度、风险和质量，而不是只在最后导出结果。",
    ],
    "测试与验收": [
        "测试与验收章节用于证明项目可以运行、可以检查、可以提交。与普通功能测试不同，本项目的验收重点是确认需求到验收标准、测试用例、追溯矩阵和PM确认稿之间是否形成闭环。",
        "报告把功能验收、接口验收和页面截图结合起来说明：功能层面看工作台是否满足PM使用场景，接口层面看数据是否稳定返回，报告层面看截图和文字是否能够支撑课程提交。",
    ],
    "本地历史知识库与多项目工作区": [
        "组织过程资产是项目经理做判断的重要依据。本项目使用本地历史案例库模拟企业项目沉淀，使系统能够根据相似案例给出风险提示、返工估计和管理建议。",
        "多项目工作区解决的是演示平台常见的“一次性页面”问题。项目切换后，PRD、分析快照、Kanban状态和PM确认记录能够分别保存，报告也能说明平台具备持续使用的项目管理基础。",
    ],
    "团队能力画像与派工建议": [
        "资源计划不能只写角色名称，还要说明为什么某项任务适合某个成员承担。本项目通过成员技能、周容量、当前负载和历史质量评分生成派工建议，再交由PM确认。",
        "该章节体现项目管理中的责任分配和资源平衡思想。系统建议只是辅助，项目经理仍可以修改负责人、工时和备注，确保最终计划符合团队真实情况。",
    ],
}


SECTION_INTROS.update(
    {
        "项目概述与建设目标": [
            "本报告以智考云在线考试系统为业务案例，最终交付物定位为“项目经理工作台”。报告不再把系统描述拆成大量零散章节，而是按照项目经理真实工作路径组织正文：先说明为什么做、做什么，再说明如何规划、如何控制、如何验收和如何提交。",
            "项目的核心建设目标是把PRD从静态说明书转化为可评审、可排期、可派工、可验收、可追踪的项目资产。系统围绕需求质量审计、组织过程资产、任务计划、风险控制和质量验收形成闭环，帮助PM更早发现范围不清、进度不稳和验收依据不足的问题。",
            "从课程设计角度看，本项目既要有可运行的软件系统，也要能体现软件项目管理知识。报告正文会把范围、组织、进度、成本、质量、风险、沟通、变更和验收全部落实到界面、图表、检查清单和过程证据中，避免只停留在概念说明。",
        ],
        "项目范围、组织与管理方法": [
            "本章合并原先的范围、组织结构和管理方法内容，集中说明本期交付边界、团队职责和PM管理机制。这样处理后，读者可以先明确项目不做什么、由谁负责、如何协作，再进入后续需求分析和系统实现。",
            "智考云项目经理工作台的本期范围必须可运行、可演示、可提交。系统重点服务PM的日常决策，不追求一次性覆盖所有企业级功能；对真实统一认证、多租户、复杂权限审批和第三方平台深度集成等内容，报告明确放入后期升级。",
            "团队成员为林博逸、杨念念、厉仁杰。报告中的组织结构按课程项目规模设计，强调项目经理负责范围确认、计划协调、质量把关和最终提交，小组成员围绕需求整理、页面验证、报告材料和验收检查协同推进。",
        ],
        "需求分析与组织过程资产": [
            "本章把需求工程、质量审计和历史知识库合并说明。项目经理真正需要的不是一段自动生成文本，而是能够解释“为什么这条需求有风险、为什么这个验收标准成立、为什么这个任务需要优先处理”的依据链。",
            "系统先对PRD进行结构化抽取，再结合需求质量规则、测试模板和历史案例生成评审结论。组织过程资产在这里承担两类作用：一是复用以往项目中的风险和验收经验，二是让生成结果具备可追溯依据，便于PM在评审会上说明判断来源。",
            "智考云案例当前包含40条需求和约100条历史案例知识。报告将这些数据作为课程设计验证数据使用，说明平台能够从单次演示页面扩展为可持续沉淀项目经验的轻量工作区。",
        ],
        "系统架构与功能实现": [
            "本章将总体架构、前后端设计、数据流和核心界面放在一起说明。系统采用轻量Web架构，降低部署难度，同时保留PM从输入PRD到输出管理结论的完整流程。",
            "功能实现的重点不是堆叠按钮，而是让页面信息层级服务项目经理决策：顶部展示项目状态和健康度，中部展示行动中心、计划、质量和变更信息，底部或侧栏保留可追溯依据和可编辑交付物。",
            "系统设计中刻意保留PM修订和确认机制。智能生成结果只能作为系统初稿，项目经理可以编辑、保存并标记正式版本，导出时优先采用PM确认稿，以体现真实项目中“建议可自动生成，责任必须由PM确认”的原则。",
        ],
        "计划、进度、成本与资源管理": [
            "本章合并WBS、甘特图、成本估算和团队资源计划。对PM而言，计划不是单独的一张表，而是由范围、任务、人员、工时、风险和里程碑共同构成的控制工具。",
            "系统根据需求复杂度、风险等级、接口依赖和测试覆盖目标生成工作包与阶段计划，再结合成员技能、周容量和历史质量评分形成派工建议。这样报告中的计划内容既有传统项目管理结构，也能展示智能辅助带来的数据化判断。",
            "成本估算以人力工时为核心，不夸大为企业级预算系统。课程报告中将人日成本、返工工时、风险缓冲和资源负载统一解释，使计划、成本和资源之间形成可追踪关系。",
        ],
        "质量保证、测试与验收": [
            "本章是最终提交前最重要的质量证明。报告把需求质量、验收标准、测试覆盖、接口稳定和PDF图文检查放在同一章中说明，避免质量只被理解为最后阶段的测试。",
            "系统把质量控制前移到PRD输入阶段：先识别模糊词、缺少量化指标、异常场景不足和验收依据缺失，再生成可执行的验收标准和测试用例，最后通过质量验收中心给出是否可提交的判断。",
            "报告验收同样纳入质量范围。最终版本需要检查章节是否过多、正文是否充分、图片是否清晰、团队成员是否正确、附录是否适量、PDF关键页是否存在裁切或空白。只有系统和报告同时通过，才符合“可直接提交”的要求。",
        ],
        "风险、沟通与变更控制": [
            "本章将风险管理、干系人沟通和变更控制合并展开。真实项目中，这三类活动经常同时发生：需求变更会引发风险，风险需要沟通确认，沟通结论又会影响范围和计划。",
            "系统通过概率影响矩阵呈现风险，通过沟通矩阵明确参与角色，通过版本对比识别新增、删除、修改需求及返工工时。PM可以据此判断哪些变更进入当前迭代，哪些需要延后，哪些必须先完成业务澄清。",
            "本章的重点是把不确定性变成可管理对象。报告不只列风险名称，还说明风险来源、受影响交付物、应对策略、沟通责任和复验动作，使项目控制过程更完整。",
        ],
        "实施过程、界面展示与PM闭环": [
            "本章集中展示已经完善后的PM工作台界面。与早期偏技术演示的页面不同，当前界面围绕总览、质量、交付、范围、计划、资源、变更和依据等PM常用视角组织信息。",
            "实施过程按“识别问题、组织澄清、生成初稿、PM修订、质量验收、导出提交”的顺序展开。报告会把关键界面截图放入正文，而不是堆到附录，从而让读者直接看到系统如何支持PM完成日常管理闭环。",
            "为了保证展示清晰，底层执行记录和技术细节默认作为依据或验收材料折叠呈现，正文重点解释项目经理能看到什么、据此做什么决策，以及这些决策如何影响计划、风险和交付质量。",
        ],
        "数据、部署与后期升级": [
            "本章说明项目如何运行、数据从哪里来、后续如何扩展。课程设计版本采用本地SQLite和示例数据，便于稳定演示；后期进入真实团队时，可接入企业知识库、缺陷系统、任务系统和权限体系。",
            "数据设计强调过程资产沉淀。项目、历史案例、成员画像和PM确认记录分别保存，避免一次性演示后丢失上下文，也使报告能够说明平台具备持续使用的基础。",
            "后期升级不作为本期交付的替代，而是说明当前架构留下的扩展方向。报告会区分已经实现、演示可用和未来可增强的内容，保证提交材料口径清晰。",
        ],
        "项目总结": [
            "本章对课程设计成果进行收束，重点说明项目完成了什么、管理价值体现在哪里、当前仍有哪些不足，以及后续如何继续演进。",
            "总结部分不再重复前文截图和清单，而是从PM实际使用角度评价系统：能否帮助识别需求问题，能否辅助计划和派工，能否降低变更和质量风险，能否形成可提交的项目报告。",
        ],
    }
)


PARAGRAPH_BANK = {
    "行业背景": [
        "在软件项目管理实践中，需求文档往往承担沟通、评审、开发和测试的共同输入作用。传统流程中，产品经理完成PRD后，测试人员需要人工识别验收点，开发人员需要再次理解业务规则，项目经理还需要从需求中拆解任务和评估风险。该过程存在理解口径不一致、反馈周期长、项目计划滞后等问题。",
        "本项目选择“基于证据增强与大语言模型的软件需求智能分析与测试用例生成平台”，并进一步扩展为面向项目经理的智能项目管理工作台。系统不是简单调用大模型生成文本，而是在规则审计、检索增强、证据约束和项目管理知识之间建立闭环。",
    ],
    "课程设计目标": [
        "课程设计目标是完成一个具有演示价值的软件项目，并围绕该项目完成完整的软件项目管理过程。系统需要体现项目背景、范围定义、进度规划、成本估算、质量保证、干系人期望管理、沟通管理、风险管理、实施与监控等内容，同时融入智能项目管理方法。",
        "本项目将智能项目管理重点落在“需求分析智能化”方向：通过大语言模型、组织过程资产库、质量审计规则和Few-shot思想，将PRD自动转化为验收标准、测试用例、任务拆解、风险矩阵和项目文档素材。",
    ],
    "项目痛点分析": [
        "需求评审阶段常见痛点包括：模糊词难以量化、异常场景容易遗漏、测试用例编写滞后、项目经理难以及时判断需求风险、变更影响无法快速定位。若这些问题在项目早期没有解决，会在开发和测试阶段造成返工。",
        "因此，本项目把“需求质量”视为项目管理的前置控制点。系统在需求输入后立即给出审计结果、证据来源、验收标准和项目管理决策建议，使项目经理能够更早识别范围、进度、质量和风险问题。",
    ],
    "项目范围说明": [
        "本期项目范围包括PRD导入、结构化需求抽取、本地规则审计、决策依据检索、验收标准生成、测试用例生成、追溯矩阵、PM驾驶舱、WBS计划、甘特图、变更影响分析、干系人沟通矩阵以及Markdown报告导出。",
        "项目范围不包括复杂登录权限、多用户协同数据库、企业级权限体系和真实Jira集成。这些内容被放入后期升级计划，以保证课程设计阶段的可演示性和稳定性。",
    ],
    "总体架构": [
        "系统采用轻量级Web架构。后端提供演示接口，前端构建单页工作台。后端模块包括需求抽取、质量审计、知识库证据检索、验收标准生成、测试用例生成、追溯矩阵、项目管理分析和导出服务。",
        "大语言模型能力通过智能生成接口接入，本地不需要GPU。证据增强检索使用本地Markdown知识库，包含需求质量规范、测试用例模板和历史案例。",
    ],
    "需求分析智能化": [
        "本项目重点实践智能项目管理Topic 1：需求分析智能化。系统将PRD视为可执行输入，而不是仅供人工阅读的参考资料。通过结构化抽取，系统先把自然语言需求转换为统一字段，再结合审计规则和决策依据生成可验证的验收标准。",
        "为了降低大模型幻觉，系统在生成前检索质量规范、测试模板和历史案例，并要求生成结果保留evidence_ids。这样每条验收标准和测试用例都能追溯到证据来源。",
    ],
    "项目经理驾驶舱": [
        "项目经理驾驶舱聚合项目健康度、待评审需求、高风险需求、范围不清项、预估工作量、测试覆盖率和决策依据数。健康度不是由大模型主观判断，而是由需求质量评分、测试覆盖率、风险数和范围不清项加权计算。",
        "该设计使项目经理能够在PRD输入后快速获得管理视角，而不必等待开发和测试阶段才发现范围、质量和进度问题。",
    ],
    "阶段划分": [
        "WBS将项目划分为需求澄清与范围冻结、架构与接口设计、前后端功能实现、测试验证与质量保证、验收交付与项目文档五个阶段。每个阶段给出负责人、工作量、交付物和占比。",
        "WBS不是静态模板，而是由系统根据任务拆解结果聚合生成。需求风险越高、接口和安全因素越多，相关阶段工作量越高。",
    ],
    "进度估算方法": [
        "系统使用任务角色和预估工时生成甘特图初稿。阶段时长按工作量换算为周，并允许架构设计与开发阶段存在部分重叠，以贴近实际敏捷迭代过程。",
        "甘特图用于课堂演示时非常直观，可以说明系统不仅能分析需求，还能辅助项目经理形成进度规划。",
    ],
    "成本估算依据": [
        "成本估算以人力工时为核心。系统按照产品、前端、后端、测试和技术负责人角色分解任务，并依据风险等级、接口复杂度、数据口径和安全因素调整工时。",
        "在课程设计中，可将人力成本按统一单价折算。例如每人日8小时，每人日成本为800元，则总成本可由任务总工时直接估算。",
    ],
    "质量目标": [
        "质量目标包括需求描述可量化、验收标准可执行、测试用例可追溯、风险项可管理、导出报告可复用。系统通过质量审计规则识别模糊词、缺少量化指标、不可测试描述和异常场景缺失。",
        "质量保证不是只发生在测试阶段，而是从PRD输入时就开始。系统将需求质量问题转化为评审队列和澄清问题，实现前置质量控制。",
    ],
    "干系人识别": [
        "项目干系人包括项目经理、产品经理、技术负责人、前端工程师、后端工程师、测试工程师和业务负责人。系统根据任务拆解和澄清问题生成沟通矩阵，明确每类角色的关注点、沟通频率和交付物。",
        "干系人管理的重点是期望对齐。项目经理需要让业务方确认范围，让技术方确认接口和风险，让测试方确认验收标准和回归范围。",
    ],
    "风险识别方法": [
        "系统采用概率与影响度二维矩阵识别风险。概率主要来自审计问题数量、模糊词数量和证据不足情况；影响度主要来自权限安全、接口幂等、数据口径、非功能需求等因素。",
        "风险矩阵将需求级问题转化为项目级监控对象，使项目经理能够决定哪些需求优先评审、哪些任务需要增加测试或技术评审。",
    ],
    "变更流程": [
        "需求变更控制流程包括提出变更、识别影响对象、估算返工工时、评估风险等级、确认是否进入迭代、更新测试和追溯矩阵。系统自动展示每条需求变更可能影响的任务、验收标准、测试用例、接口设计和数据口径。",
        "该功能解决了“需求改一点，项目影响不清楚”的问题，符合项目监控和变更控制要求。",
    ],
    "驾驶舱界面": [
        "Demo首页展示项目健康度、待评审需求、高风险需求、范围不清项、预估工作量、测试覆盖率和决策依据数。页面采用单页驾驶舱布局，减少跳转，适合课堂演示。",
        "左侧为文档输入和运行控制，中间为项目管理决策区，右侧和下方展示证据流与生成产物。",
    ],
    "运行环境": [
        "项目运行环境包括Windows系统、Python虚拟环境、Starlette、Uvicorn、智能生成服务兼容OpenAI接口、python-dotenv、pandas、openpyxl等依赖。由于大模型推理在云端完成，本地无需GPU或CUDA。",
        "启动高级Demo时运行启动脚本即可访问http://localhost:8601。若未配置智能生成接口密钥，系统仍可使用本地规则模式完成演示。",
    ],
    "算法现状": [
        "当前算法采用规则审计、字符n-gram混合检索、关键词命中、来源加权和大语言模型生成相结合的方案。规则部分保证稳定性，证据检索部分提供约束，大语言模型部分提升自然语言生成质量。",
        "后期可以接入向量数据库、企业知识库、Jira历史数据和更强的任务工期预测模型，使系统进一步接近真实企业级智能项目管理平台。",
    ],
    "成果总结": [
        "本项目完成了从需求输入到项目管理决策的完整流程演示。系统不仅能够生成验收标准和测试用例，还能生成WBS、甘特图、风险矩阵、沟通矩阵、变更影响和报告素材。",
        "项目亮点在于将知识库证据检索与软件项目管理知识结合，使系统不只是生成文本，而是参与需求质量控制、计划编制和项目监控。",
    ],
}


def paragraphs_for(section_title: str, sub_title: str) -> list[str]:
    if sub_title in PARAGRAPH_BANK:
        return PARAGRAPH_BANK[sub_title]
    return [
        f"{sub_title}是{section_title}中的重要组成部分。本项目围绕证据增强需求智能分析平台展开，将该部分落实到可执行的管理活动、可检查的交付物和可量化的评价指标中。通过这种方式，课程中的项目管理知识不再停留在概念描述，而是与实际Demo功能形成对应关系。",
        f"在实施过程中，{sub_title}需要结合需求复杂度、团队角色、质量目标和风险状态进行动态调整。系统生成的数据可以作为项目经理制定计划、组织评审、跟踪进度和撰写报告的基础材料。",
    ]


def copy_assets(project_dir: Path, report_dir: Path) -> None:
    assets_dir = report_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    asset_names = [
        "demo_dashboard.png",
        "demo_metrics.png",
        "demo_pm_action_center.png",
        "demo_collab_dashboard.png",
        "demo_reqeval_panel.png",
        "demo_plan_center.png",
        "demo_wbs_panel.png",
        "demo_gantt_panel.png",
        "demo_control_tower.png",
        "demo_pm_decision.png",
        "demo_review_queue.png",
        "demo_risk_matrix.png",
        "demo_rag_outputs.png",
        "demo_rag_graph.png",
        "demo_output_panel.png",
        "demo_version_compare.png",
        "demo_version_compare_detail.png",
        "demo_kanban_refine.png",
        "demo_kanban_board.png",
        "demo_refine_panel.png",
        "demo_editable_center.png",
        "demo_editable_detail.png",
        "demo_multi_project_workspace.png",
        "demo_history_evidence.png",
        "demo_assignment_center.png",
        "demo_team_profile.png",
        "demo_assignment_table.png",
        "demo_quality_center.png",
        "demo_quality_decision.png",
    ]
    for name in asset_names:
        source = project_dir / "report_assets" / name
        if source.exists():
            shutil.copy2(source, assets_dir / name)


def preamble() -> str:
    return r"""
\documentclass[UTF8,cs4size,fontset=windows]{ctexart}
\usepackage{graphicx}
\usepackage{longtable}
\usepackage{booktabs}
\usepackage{array}
\usepackage{geometry}
\usepackage{fancyhdr}
\usepackage{titlesec}
\usepackage{setspace}
\usepackage{float}
\usepackage{caption}
\usepackage{enumitem}
\usepackage{hyperref}
\usepackage{xcolor}
\usepackage{listings}
\usepackage{tikz}
\usetikzlibrary{positioning,arrows.meta,shapes.geometric,calc}
\geometry{top=2.54cm,bottom=2.54cm,left=3.175cm,right=3.175cm}
\setmainfont{Times New Roman}
\setCJKmainfont{SimSun}[AutoFakeBold]
\setCJKsansfont{SimHei}[AutoFakeBold]
\ctexset{linestretch=1.45}
\setstretch{1.45}
\setlength{\parindent}{2em}
\setlength{\parskip}{0.35em}
\renewcommand{\arraystretch}{1.25}
\setlist{leftmargin=2em,itemsep=0.25em,parsep=0.2em}
\definecolor{mainblue}{HTML}{1D4ED8}
\definecolor{softgray}{HTML}{F8FAFC}
\definecolor{linegray}{HTML}{D8E0EA}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[C]{\fontsize{9pt}{11pt}\selectfont\songti《软件项目管理》课程设计报告}
\fancyfoot[C]{\fontsize{10.5pt}{12pt}\selectfont\thepage}
\renewcommand{\headrulewidth}{0.5pt}
\titleformat{\section}[block]{\centering\fontsize{16pt}{20pt}\selectfont\heiti\bfseries}{\thesection}{1em}{}
\titleformat{\subsection}{\fontsize{14pt}{18pt}\selectfont\heiti\bfseries}{\thesubsection}{1em}{}
\titleformat{\subsubsection}{\fontsize{12pt}{16pt}\selectfont\heiti\bfseries}{\thesubsubsection}{1em}{}
\hypersetup{colorlinks=true,linkcolor=black,urlcolor=mainblue}
\lstdefinestyle{codestyle}{
  backgroundcolor=\color{softgray},
  basicstyle=\ttfamily\small,
  breaklines=true,
  frame=single,
  rulecolor=\color{linegray},
  numbers=left,
  numberstyle=\tiny\color{gray}
}
\lstset{style=codestyle}
\captionsetup{font=small,labelfont=bf,labelsep=quad}
\begin{document}
"""


def cover() -> str:
    return r"""
\begin{titlepage}
\thispagestyle{empty}
\begin{center}
\vspace*{1.0cm}
{\fontsize{24pt}{30pt}\selectfont\heiti\bfseries 软件项目管理课程设计报告\par}
\vspace{0.8cm}
{\fontsize{20pt}{26pt}\selectfont\heiti\bfseries 智考云项目经理工作台：需求分析智能化与项目管理闭环\par}
\vspace{1.2cm}
\begin{tikzpicture}
\node[draw=mainblue,line width=1pt,rounded corners=4pt,minimum width=12cm,minimum height=4.4cm,fill=softgray](box){};
\node[align=center] at (box.center){\fontsize{15pt}{22pt}\selectfont\songti 项目方向：智能项目管理 / 需求分析智能化\\[0.5em]管理主线：需求质量审计 + 组织过程资产\\[0.35em]PM决策分析 + 质量验收\\[0.5em]交付内容：源码、演示系统、项目管理报告、后期升级说明};
\end{tikzpicture}
\vspace{1.2cm}
{\fontsize{14pt}{22pt}\selectfont\songti
\begin{tabular}{r@{\quad}p{8.5cm}}
项目组长：& 林博逸 \\
团队成员：& 林博逸、杨念念、厉仁杰 \\
项目名称：& 智考云项目经理工作台 \\
课程主题：& 软件项目管理课程设计 \\
提交日期：& 2026年6月 \\
\end{tabular}}
\vfill
{\fontsize{12pt}{18pt}\selectfont\songti 本报告已按课程要求整理项目管理计划、界面截图和后期完善升级说明。}
\end{center}
\end{titlepage}
\pagenumbering{roman}
\tableofcontents
\clearpage
\pagenumbering{arabic}
"""


def figure_block(
    filename: str,
    caption: str,
    width: str = r"0.92\textwidth",
    height: str = r"0.46\textheight",
) -> str:
    return (
        r"\begin{figure}[H]" + "\n"
        r"\centering" + "\n"
        rf"\includegraphics[width={width},height={height},keepaspectratio]{{assets/{filename}}}" + "\n"
        rf"\caption{{{escape_latex(caption)}}}" + "\n"
        r"\end{figure}" + "\n"
    )


def pm_closed_loop_diagram() -> str:
    return r"""
\begin{figure}[H]
\centering
\resizebox{0.96\textwidth}{!}{
\begin{tikzpicture}[node distance=1.35cm and 1.4cm, >={Stealth[length=3mm]}]
\tikzset{
  pmnode/.style={draw=mainblue, line width=0.7pt, rounded corners=3pt, fill=softgray, align=center, minimum width=2.8cm, minimum height=0.95cm, font=\small\songti},
  pmarrow/.style={->, line width=0.8pt, draw=mainblue}
}
\node[pmnode] (prd) {PRD输入\\需求整理};
\node[pmnode, right=of prd] (audit) {质量审计\\问题识别};
\node[pmnode, right=of audit] (evidence) {组织过程资产\\决策依据};
\node[pmnode, right=of evidence] (action) {PM行动中心\\优先级判断};
\node[pmnode, below=of action] (confirm) {PM修订确认\\责任闭环};
\node[pmnode, left=of confirm] (plan) {计划派工\\进度成本控制};
\node[pmnode, left=of plan] (quality) {质量验收\\阻塞项复验};
\node[pmnode, left=of quality] (report) {报告导出\\提交材料};
\draw[pmarrow] (prd) -- (audit);
\draw[pmarrow] (audit) -- (evidence);
\draw[pmarrow] (evidence) -- (action);
\draw[pmarrow] (action) -- (confirm);
\draw[pmarrow] (confirm) -- (plan);
\draw[pmarrow] (plan) -- (quality);
\draw[pmarrow] (quality) -- (report);
\draw[pmarrow, dashed] (report.north) to[out=130,in=230] node[left,align=center,font=\small\songti]{过程资产\\沉淀} (prd.south);
\end{tikzpicture}}
\caption{项目经理工作台的需求、计划、验收与提交闭环}
\end{figure}
"""


def traceability_diagram() -> str:
    return r"""
\begin{figure}[H]
\centering
\resizebox{0.96\textwidth}{!}{
\begin{tikzpicture}[node distance=0.95cm and 0.95cm, >={Stealth[length=3mm]}]
\tikzset{
  tracenode/.style={draw=mainblue, line width=0.7pt, rounded corners=3pt, fill=softgray, align=center, minimum width=2.35cm, minimum height=0.9cm, font=\small\songti},
  tracearrow/.style={->, line width=0.8pt, draw=mainblue}
}
\node[tracenode] (r) {需求编号\\与原文};
\node[tracenode, right=of r] (q) {质量问题\\模糊边界};
\node[tracenode, right=of q] (c) {澄清问题\\业务回答};
\node[tracenode, right=of c] (a) {验收标准\\可量化条件};
\node[tracenode, below=of a] (t) {测试用例\\覆盖场景};
\node[tracenode, left=of t] (risk) {风险矩阵\\影响等级};
\node[tracenode, left=of risk] (task) {WBS任务\\负责人};
\node[tracenode, left=of task] (doc) {PM确认稿\\报告证据};
\draw[tracearrow] (r) -- (q);
\draw[tracearrow] (q) -- (c);
\draw[tracearrow] (c) -- (a);
\draw[tracearrow] (a) -- (t);
\draw[tracearrow] (t) -- (risk);
\draw[tracearrow] (risk) -- (task);
\draw[tracearrow] (task) -- (doc);
\draw[tracearrow, dashed] (doc.north) to[out=110,in=250] node[left,align=center,font=\small\songti]{变更或复验\\回写需求} (r.south);
\end{tikzpicture}}
\caption{从需求到验收、测试、计划和报告的追溯关系}
\end{figure}
"""


def system_architecture_diagram() -> str:
    return r"""
\begin{figure}[H]
\centering
\resizebox{0.96\textwidth}{!}{
\begin{tikzpicture}[node distance=0.9cm and 0.8cm, >={Stealth[length=3mm]}]
\tikzset{
  layer/.style={draw=mainblue, line width=0.7pt, rounded corners=3pt, fill=softgray, align=center, minimum width=3.0cm, minimum height=0.9cm, font=\small\songti},
  labelbox/.style={font=\small\heiti, align=right},
  archarrow/.style={->, line width=0.8pt, draw=mainblue}
}
\node[labelbox] (ui_label) {用户层};
\node[layer, right=0.6cm of ui_label] (dash) {PM驾驶舱};
\node[layer, right=of dash] (quality) {质量验收中心};
\node[layer, right=of quality] (plan) {计划资源视图};
\node[labelbox, below=of ui_label] (svc_label) {服务层};
\node[layer, right=0.6cm of svc_label] (extract) {需求抽取};
\node[layer, right=of extract] (audit) {质量审计};
\node[layer, right=of audit] (control) {计划/风险/变更};
\node[labelbox, below=of svc_label] (data_label) {数据层};
\node[layer, right=0.6cm of data_label] (snapshot) {项目快照};
\node[layer, right=of snapshot] (knowledge) {历史案例};
\node[layer, right=of knowledge] (member) {团队画像};
\draw[archarrow] (dash) -- (extract);
\draw[archarrow] (quality) -- (audit);
\draw[archarrow] (plan) -- (control);
\draw[archarrow] (extract) -- (snapshot);
\draw[archarrow] (audit) -- (knowledge);
\draw[archarrow] (control) -- (member);
\draw[archarrow, dashed] (knowledge.north) to[out=90,in=270] (audit.south);
\draw[archarrow, dashed] (member.north) to[out=90,in=270] (control.south);
\end{tikzpicture}}
\caption{智考云项目经理工作台的三层功能架构}
\end{figure}
"""


def quality_gate_diagram() -> str:
    return r"""
\begin{figure}[H]
\centering
\resizebox{0.94\textwidth}{!}{
\begin{tikzpicture}[node distance=1.0cm and 1.05cm, >={Stealth[length=3mm]}]
\tikzset{
  qnode/.style={draw=mainblue, line width=0.7pt, rounded corners=3pt, fill=softgray, align=center, minimum width=2.7cm, minimum height=0.95cm, font=\small\songti},
  decision/.style={diamond, draw=mainblue, line width=0.7pt, fill=softgray, align=center, aspect=2.1, inner sep=1pt, font=\small\songti},
  qarrow/.style={->, line width=0.8pt, draw=mainblue}
}
\node[qnode] (input) {验收入口\\需求与计划};
\node[qnode, right=of input] (check) {质量检查\\证据追溯};
\node[decision, right=of check] (ready) {是否存在\\阻塞项};
\node[qnode, right=of ready] (submit) {可提交\\导出报告};
\node[qnode, below=of ready] (fix) {PM修订\\补充证据};
\node[qnode, left=of fix] (retest) {复验任务\\关闭问题};
\draw[qarrow] (input) -- (check);
\draw[qarrow] (check) -- (ready);
\draw[qarrow] (ready) -- node[above,font=\small\songti]{否} (submit);
\draw[qarrow] (ready) -- node[right,font=\small\songti]{是} (fix);
\draw[qarrow] (fix) -- (retest);
\draw[qarrow] (retest) |- (check);
\end{tikzpicture}}
\caption{质量验收中心的提交门禁与复验流程}
\end{figure}
"""


def build_main_sections() -> str:
    figures = [
        ("demo_dashboard.png", "项目经理需求评审驾驶舱首页"),
        ("demo_plan_center.png", "计划与控制中心界面"),
        ("demo_rag_outputs.png", "决策依据流与生成产物界面"),
    ]
    figure_sections = {4: 0, 6: 1, 8: 1, 16: 2}
    parts: list[str] = []
    for index, (title, subs) in enumerate(SECTION_PLAN, 1):
        parts.append(section(title))
        if index in figure_sections:
            parts.append(figure_block(*figures[figure_sections[index]]))
        for sub in subs:
            parts.append(subsection(sub))
            for text in paragraphs_for(title, sub):
                parts.append(para(text))
            parts.append(
                itemize(
                    [
                        "管理输入：来自PRD、需求审计、决策依据、任务拆解和风险矩阵。",
                        "管理输出：形成可检查的计划、清单、评审结论或交付物。",
                        "监控方式：通过驾驶舱指标、阶段评审和变更影响分析持续跟踪。",
                    ]
                )
            )
        if index in {2, 7, 8, 10, 11, 12, 13, 14, 18, 19}:
            parts.append(management_table())
        parts.append(r"\clearpage" + "\n")
    return "".join(parts)


def appendix() -> str:
    rows = [
        ("PRD输入", "支持示例文档和文本导入", "提供统一需求入口"),
        ("需求审计", "检测模糊词、量化指标和异常场景", "提前控制需求质量"),
        ("决策依据", "检索质量规范、测试模板和历史案例", "降低依据不足风险"),
        ("验收标准生成", "生成结构化验收标准", "打通需求到验收"),
        ("测试用例", "生成可执行测试步骤", "支持质量保证"),
        ("PM驾驶舱", "展示健康度、风险、工作量和覆盖率", "支持项目监控"),
        ("WBS与甘特图", "自动生成阶段计划", "支持进度管理"),
        ("变更影响", "估算返工与影响对象", "支持变更控制"),
        ("沟通矩阵", "生成干系人沟通策略", "支持期望管理"),
    ]
    parts = [
        appendix_section("附录A：核心功能清单"),
        r"\begin{longtable}{p{0.22\textwidth}p{0.34\textwidth}p{0.30\textwidth}}",
        r"\toprule",
        r"模块 & 功能 & 项目管理意义\\",
        r"\midrule",
    ]
    parts.extend(
        f"{escape_latex(a)} & {escape_latex(b)} & {escape_latex(c)}\\\\"
        for a, b, c in rows
    )
    parts.extend([r"\bottomrule", r"\end{longtable}", r"\clearpage"])
    parts.append(appendix_section("附录B：后期完善升级说明"))
    parts.append(
        para(
            "后期可从技术、环境、数据、模型和UI五个方向继续升级。技术方面，可以将当前本地Markdown知识库替换为向量数据库，加入文档切片、Embedding召回和重排序模型。环境方面，可以提供Docker部署脚本和一键启动脚本。数据方面，可以建设高质量PRD、验收标准、测试用例和历史缺陷数据集。模型方面，可以引入更严格的Few-shot样例、评审Agent和自动打分模型。UI方面，可以增加项目版本对比、多人协作和可下载Word/PDF报告。"
        )
    )
    parts.append(
        para(
            "本项目当前版本已能够满足课程设计演示要求，后续若进入真实团队场景，建议接入Jira、Git提交记录、缺陷管理系统和企业知识库，使智能项目管理从Demo扩展为真实项目管理辅助平台。"
        )
    )
    parts.append(r"\clearpage" + "\n")
    for i in range(1, APPENDIX_RECORD_COUNT + 1):
        parts.append(section(f"附录C-{i}：项目管理过程记录模板"))
        parts.append(
            para(
                "本页用于补充项目实施过程中的会议、评审、风险、变更和质量记录。课程提交时可以根据实际小组过程替换为真实记录，也可以作为项目经理持续监控项目状态的过程资产。"
            )
        )
        parts.extend(
            [
                r"\begin{longtable}{p{0.22\textwidth}p{0.66\textwidth}}",
                r"\toprule",
                r"记录项 & 内容\\",
                r"\midrule",
            ]
        )
        for key, value in [
            ("会议主题", "需求评审与项目计划同步"),
            ("参与人员", "项目经理、产品经理、开发、测试、业务负责人"),
            ("主要结论", "确认需求范围，识别风险项，更新任务计划"),
            ("待办事项", "补充量化指标、完善测试用例、更新风险矩阵"),
            ("跟踪方式", "下一次例会检查完成状态"),
            ("过程资产", "会议纪要、评审记录、变更单和风险登记册"),
        ]:
            parts.append(f"{escape_latex(key)} & {escape_latex(value)}\\\\")
        parts.extend([r"\bottomrule", r"\end{longtable}", r"\clearpage"])
    return "\n".join(parts) + "\n"


def section_focus_paragraphs(section_title: str, sub_title: str) -> list[str]:
    """Fallback copy for report sections that do not have a hand-written block."""
    if "范围" in section_title:
        return [
            f"{sub_title}用于把课堂项目从一个宽泛想法收敛为可交付、可验收、可演示的范围边界。本项目把PRD输入、需求抽取、决策依据、验收标准、测试用例、PM驾驶舱和报告导出作为本期核心，把企业级权限、多租户协作、真实Jira集成等内容放入后期升级，避免范围蔓延。",
            f"在{sub_title}执行过程中，项目经理需要关注需求描述是否具备清晰对象、触发条件、处理规则、异常场景和验收指标。系统通过范围控制、模糊词审计和变更影响分析，把不可量化的需求转化为待澄清事项，从源头降低返工概率。",
        ]
    if "进度" in section_title or "WBS" in section_title:
        return [
            f"{sub_title}强调把需求分析结果落到可排期的工作包上。系统根据需求数量、风险等级、接口复杂度和测试覆盖目标生成WBS与甘特图初稿，使项目经理能够在演示阶段直观看到任务阶段、预计工时、依赖关系和里程碑节点。",
            f"在{sub_title}实施时，团队不把计划视为一次性文档，而是结合评审队列、变更影响和风险矩阵持续调整。若某条高风险需求仍缺少量化指标，相关开发与测试任务会被标记为需要前置澄清，从而减少后续排期失真。",
        ]
    if "成本" in section_title:
        return [
            f"{sub_title}以人力工时为主要估算基础，并结合角色分工、需求复杂度和风险等级进行修正。系统生成的任务拆解能够把产品、前端、后端、测试和文档工作拆开统计，便于项目经理说明成本来源，而不是只给出一个静态总价。",
            f"在{sub_title}控制中，项目经理可以把高风险需求、范围不清需求和变更影响作为成本波动来源。这样既能体现传统成本估算方法，也能体现智能项目管理中基于数据的动态预测思想。",
        ]
    if "质量" in section_title or "测试" in section_title:
        return [
            f"{sub_title}围绕需求质量、验收标准质量和测试覆盖质量展开。系统通过规则审计识别模糊词、缺少量化指标、异常场景不足等问题，再利用决策依据约束大语言模型生成验收标准和测试用例，使质量保证从编码后移到需求评审阶段之前。",
            f"在{sub_title}执行过程中，团队重点检查每条需求是否能够追溯到证据、验收标准和测试用例。若生成结果缺少证据来源或无法形成可执行测试步骤，该需求会进入评审队列，由项目经理安排澄清和复审。",
        ]
    if "干系人" in section_title or "沟通" in section_title:
        return [
            f"{sub_title}的目标是减少“信息找人”和重复确认成本。系统根据需求模块、任务角色、风险类型和澄清问题生成干系人沟通矩阵，帮助项目经理判断哪些问题需要产品、业务、开发、测试或技术负责人参与。",
            f"在{sub_title}落地时，沟通输出不只是会议纪要，而是可执行的问题清单、责任角色、沟通频率和交付物。这样可以把课堂项目管理中的期望管理和沟通管理转化为Demo界面中的真实功能。",
        ]
    if "风险" in section_title or "变更" in section_title:
        return [
            f"{sub_title}把单条需求中的不确定性上升为项目级监控对象。系统按照概率和影响度生成风险矩阵，概率来自审计问题、模糊词和依赖复杂度，影响度来自权限、安全、接口、数据一致性和非功能指标等因素。",
            f"在{sub_title}处理过程中，项目经理可以优先关注高概率高影响需求，并通过澄清问题、补充验收标准、增加测试用例和调整排期来降低风险。变更发生时，系统会同步估算返工工时和受影响的交付物。",
        ]
    if "智能项目管理" in section_title or "需求工程" in section_title:
        return [
            f"{sub_title}体现本项目与普通大语言模型文本生成工具的核心区别：系统不是直接把PRD丢给模型回答，而是先抽取结构化需求，再经过质量审计、决策依据检索和Few-shot约束，最后生成可追溯的验收标准、测试用例和项目管理建议。",
            f"在{sub_title}中，知识库证据检索的作用是提供质量规范、测试模板和历史案例证据；规则审计的作用是稳定识别模糊表达；大语言模型的作用是提高自然语言生成质量。三者组合后，输出结果更适合项目经理评审、排期、沟通和监控。",
        ]
    if "系统" in section_title or "Demo" in section_title or "环境" in section_title or "数据" in section_title or "模型" in section_title:
        return [
            f"{sub_title}说明系统如何从课程设计要求落实为可运行的软件工程成果。本项目采用轻量Web架构，避免复杂部署，同时保留PRD输入、决策依据、PM驾驶舱、任务计划、风险矩阵和报告导出的完整演示链路。",
            f"在{sub_title}设计中，团队优先保证课堂演示的稳定性和可解释性：没有智能生成接口密钥时可以运行本地规则模式，配置密钥后可以展示更自然的生成效果；所有管理结论尽量保留数据来源，便于答辩时解释技术路线。",
        ]
    return [
        f"{sub_title}是{section_title}中的关键管理内容。本项目围绕证据增强需求智能分析平台展开，把传统项目管理中的计划、控制、评审和沟通活动转化为系统可生成、可展示、可导出的数据。",
        f"在{sub_title}实施过程中，项目经理需要结合需求复杂度、团队角色、质量目标和风险状态进行动态调整。系统生成的评审队列、WBS、甘特图、风险矩阵和澄清问题可以作为持续监控项目状态的基础材料。",
    ]


def paragraphs_for(section_title: str, sub_title: str) -> list[str]:
    if sub_title in PARAGRAPH_BANK:
        return PARAGRAPH_BANK[sub_title]
    return section_focus_paragraphs(section_title, sub_title)


def section_intro(title: str) -> list[str]:
    return SECTION_INTROS.get(title, [])


def management_items(section_title: str, sub_title: str) -> list[str]:
    if "范围" in section_title:
        return [
            "管理输入：PRD原文、需求编号、模糊词清单、业务边界和本期/后期范围约束。",
            "管理输出：范围说明书、不可做范围、澄清问题、变更影响项和验收边界。",
            "监控方式：通过范围不清项数量、需求变更影响和评审关闭率持续跟踪。",
        ]
    if "进度" in section_title or "WBS" in section_title:
        return [
            "管理输入：任务拆解、角色工时、需求风险等级、接口依赖和里程碑要求。",
            "管理输出：WBS工作包、甘特图、阶段交付物、关键路径和进度检查点。",
            "监控方式：通过预估工时、阶段完成率、阻塞任务和高风险需求状态跟踪。",
        ]
    if "成本" in section_title:
        return [
            "管理输入：角色工时、人员单价、返工估算、风险缓冲和工具服务成本。",
            "管理输出：成本估算表、资源配置计划、预算缓冲和成本控制策略。",
            "监控方式：通过计划工时与实际工时差异、返工次数和范围变更频率跟踪。",
        ]
    if "质量" in section_title or "测试" in section_title:
        return [
            "管理输入：需求质量评分、决策依据、验收标准、测试用例和追溯矩阵。",
            "管理输出：质量审计结论、测试覆盖统计、缺陷预防措施和验收清单。",
            "监控方式：通过审计问题关闭率、测试覆盖率和证据追溯完整度持续跟踪。",
        ]
    if "干系人" in section_title or "沟通" in section_title:
        return [
            "管理输入：干系人角色、关注点、澄清问题、风险事项和会议节奏。",
            "管理输出：沟通矩阵、会议议题、责任角色、信息发布规则和确认记录。",
            "监控方式：通过问题响应时间、会议结论关闭率和需求确认状态跟踪。",
        ]
    if "风险" in section_title or "变更" in section_title:
        return [
            "管理输入：审计问题、依赖关系、非功能指标、安全要求和变更请求。",
            "管理输出：概率影响矩阵、风险应对策略、返工估算和受影响交付物清单。",
            "监控方式：通过高风险项数量、风险等级变化和变更审批结果持续跟踪。",
        ]
    return [
        "管理输入：PRD、需求审计、决策依据、任务拆解、风险矩阵和团队反馈。",
        "管理输出：可检查的计划、清单、评审结论、项目文档或课堂演示产物。",
        "监控方式：通过驾驶舱指标、阶段评审和变更影响分析持续跟踪项目状态。",
    ]


PARAGRAPH_BANK.update(
    {
        "核心功能范围": [
            "核心功能范围包括智考云PRD输入、结构化需求抽取、质量问题识别、验收标准生成、测试用例生成、任务拆解、风险矩阵、资源派工、质量验收和报告导出。每项功能都对应项目经理的一类管理动作，而不是单纯为了展示技术效果。",
            "在课程设计提交中，核心功能需要能够形成可观察证据：页面上能看到当前项目、需求数量、评审队列、历史知识库案例、团队派工和质量状态；报告中能看到截图、计划、清单和验收说明。",
        ],
        "非功能需求范围": [
            "非功能范围主要关注稳定性、可用性、响应速度、数据恢复和页面可读性。由于项目面向课堂演示，系统必须保证默认项目能够快速恢复，页面不能出现横向滚动或长时间空白状态。",
            "本期不追求企业级高并发部署，但保留接口健康检查、项目快照、本地SQLite数据、截图生成和PDF编译流程。这样既能满足课程提交，也能说明后续扩展的工程边界。",
        ],
        "不在本期范围": [
            "不在本期范围的内容包括真实学校统一认证、复杂权限审批、多租户隔离、真实考试业务系统接入、在线支付、消息推送集群和企业级审计平台。这些能力会显著扩大开发工作量，不适合作为本次课程设计的必交范围。",
            "将这些内容明确排除，不代表系统设计没有考虑扩展，而是为了避免范围蔓延。报告在后期升级章节中说明这些能力的接入方向，使当前版本保持可运行、可演示、可提交。",
        ],
        "团队组织结构": [
            "项目团队采用项目经理牵头、成员协同完成的轻量组织结构。林博逸负责总体规划、核心实现、演示链路和最终报告把关；杨念念、厉仁杰参与需求整理、测试验收、材料检查和报告修订。",
            "这种组织结构适合课程设计场景：角色划分清楚，沟通成本低，项目经理可以直接协调需求、开发、测试和文档，保证最终交付物口径一致。",
        ],
        "项目经理负责制": [
            "项目经理负责制体现在范围确认、计划制定、风险识别、质量验收和交付确认五个方面。系统中的PM行动中心、PM修订稿和PM确认状态，都是为了体现项目经理对结果负责，而不是让系统自动替代管理判断。",
            "当系统生成任务、验收标准或派工建议后，PM需要检查是否符合智考云项目场景，再决定是否采纳。这样的流程更贴近真实项目管理，也能在答辩时说明人机协同边界。",
        ],
        "角色职责矩阵": [
            "角色职责矩阵把产品、开发、测试、技术负责人和项目经理的责任对应到具体工作包。产品角色负责需求解释和验收口径，开发角色负责功能实现和接口数据，测试角色负责用例与缺陷反馈，项目经理负责节奏控制和交付确认。",
            "报告中的职责矩阵不是形式化表格，而是与系统派工建议、WBS、甘特图和质量验收中心相互对应。每个角色都能在工作台中找到与自己相关的任务和输出。",
        ],
        "协作机制": [
            "协作机制采用“需求评审-澄清补全-任务拆解-质量验收-交付确认”的闭环。每次评审都要留下问题、责任人、处理状态和下一步动作，避免需求讨论后无人跟进。",
            "系统通过Kanban和可编辑交付物记录协作过程：需求被识别为待澄清后，PM填写业务回答，系统生成补全稿，再由PM确认并进入验收标准和测试用例生成阶段。",
        ],
        "需求输入与抽取": [
            "需求输入支持直接粘贴PRD、载入示例文档或导入文本。系统会把自然语言需求转换为统一字段，包括需求编号、模块、参与者、内容和优先级，为后续审计和任务拆解提供结构化基础。",
            "智考云案例中，系统围绕登录权限、题库维护、智能组卷、在线考试、监考、阅卷和报表等模块生成需求清单。这样项目经理不需要从长PRD中手工摘需求，能直接进入评审和排期。",
        ],
        "组织过程资产设计": [
            "组织过程资产由质量规范、验收模板、历史案例、成员历史绩效和项目快照组成。它们共同回答三个问题：类似需求过去出过什么问题、应该如何验收、安排给谁更合适。",
            "本项目使用100条历史知识库案例支撑演示。案例包括历史需求、历史变更、历史缺陷、风险案例和会议纪要，使PM建议具有依据，而不是只依赖一次性文本生成。",
        ],
        "需求质量审计": [
            "需求质量审计重点检查模糊词、缺少量化指标、异常场景不足、权限边界不清、数据口径不明确和不可测试描述。除批量规则审计外，系统新增单条需求质量评估入口，可以输出质量分、问题类型、缺失信息、澄清问题、验收标准初稿和改写建议。",
            "对智考云项目而言，登录、监考、考试提交和成绩统计都是高风险链路。如果这些需求没有说明失败提示、断线恢复、越权处理或统计口径，系统会把它们推入评审队列，并允许PM对当前选中需求发起更细粒度的模型评估，先澄清再排期。",
        ],
        "验收标准生成": [
            "验收标准生成把需求转化为可检查条件，例如前置条件、触发动作、系统响应、异常处理和通过标准。项目经理可以据此判断开发完成后是否真正满足业务目标。",
            "本项目强调验收标准不是生成后直接提交，而是需要PM检查、修改和确认。系统保留初稿与修订稿差异，能够说明最终交付物经过人工管理判断。",
        ],
        "后端模块设计": [
            "后端模块以Starlette接口为主，提供项目列表、默认项目恢复、需求分析、版本对比、澄清补全、团队画像、知识库案例和质量验收等能力。接口保持轻量，保证课堂环境下容易启动和验证。",
            "后端同时承担过程资产保存职责：项目快照、历史案例、成员画像和派工覆盖记录存入本地SQLite，使刷新页面或切换项目后仍能恢复当前工作状态。",
        ],
        "前端交互设计": [
            "前端按项目经理工作流组织页面，分为总览、范围、计划、资源、质量、变更、依据和交付八个标签。默认视图先展示PM需要拍板的信息，底层执行细节放在次级区域。",
            "界面设计强调清晰扫描：顶部展示项目状态和关键指标，中部展示行动清单和阻塞项，侧边或下方展示具体需求、任务、风险和证据。这样比技术演示型页面更符合PM日常工作台使用习惯。",
        ],
        "数据流设计": [
            "数据流从PRD输入开始，经过需求抽取、质量审计、知识库证据检索、验收标准生成、测试用例生成、任务拆解、风险分析和报告导出。每一步的输出都会成为下一步的输入。",
            "为了避免结果不可追溯，系统保存需求编号、证据编号、测试用例、追溯矩阵和PM确认稿。项目经理在报告中可以说明每项管理结论来自哪类数据，而不是只展示最终页面。",
        ],
        "Few-shot与证据约束": [
            "Few-shot与证据约束用于提高生成内容的稳定性。系统在生成验收标准和测试用例前，会加入质量规范、测试模板和历史案例摘要，使输出更贴近项目管理语境。",
            "在报告中，这部分的重点不是宣传模型能力，而是说明为什么系统输出可以被PM使用：生成内容必须围绕需求、证据和验收边界，不能脱离项目背景随意发挥。",
        ],
        "智能化管理价值": [
            "智能化管理价值体现在提前发现问题、减少手工整理、缩短评审准备时间和提高报告复用度。项目经理不再从零编写WBS、风险矩阵和验收清单，而是在系统初稿基础上进行判断和确认。",
            "该价值符合课程设计要求中的项目管理应用导向：系统既有可运行软件，也能输出项目计划、质量计划、沟通计划、风险计划和验收材料，形成完整课程交付。",
        ],
        "工作包定义": [
            "工作包按项目管理活动拆分为需求澄清、架构设计、前端实现、后端实现、质量验收、报告整理和演示准备。每个工作包都要明确负责人、预计工时、输入材料和交付物。",
            "智考云案例中，权限登录、在线考试、监考、阅卷和报表模块具有不同复杂度。工作包定义时需要把高风险模块单独拆出，避免所有需求平均分配导致排期失真。",
        ],
        "交付物规划": [
            "交付物包括源代码、运行脚本、PM工作台页面、需求分析结果、任务计划、风险矩阵、质量验收截图、接口清单和最终PDF报告。每项交付物都要能够对应课程要求。",
            "交付物规划强调可提交性：截图必须清晰，PDF目录结构要合理，正文应说明管理过程，附录只保留必要清单和模板，不能用重复附录替代正文分析。",
        ],
        "责任分配": [
            "责任分配以团队成员能力和项目任务类型为依据。林博逸承担项目统筹和关键实现，杨念念、厉仁杰承担需求整理、验收检查、报告校对和演示支撑。",
            "系统派工建议展示的是一种管理方法：先由系统根据技能、负载和历史质量给出推荐，再由PM根据真实团队情况覆盖确认，避免机械分配。",
        ],
        "里程碑计划": [
            "项目里程碑包括需求范围冻结、核心分析链路完成、PM工作台界面完成、质量验收通过、报告初稿完成和最终提交。每个里程碑都对应可检查成果，而不是只写日期。",
            "里程碑用于控制课程设计节奏。若默认项目无法恢复、截图不清晰或报告结构不合理，就不能认为达到最终提交里程碑，必须回到对应阶段修正。",
        ],
        "关键路径分析": [
            "关键路径集中在默认项目数据准备、需求分析链路、PM界面展示、截图采集和PDF报告生成。任何一个环节不稳定，都会影响最终提交材料。",
            "因此项目把默认智考云快照恢复、浏览器八标签验收、报告图片引用检查和PDF视觉QA列为关键检查点，确保最终交付不是只在开发环境偶然可用。",
        ],
        "进度监控机制": [
            "进度监控依靠WBS阶段、甘特图、PM行动中心和问题关闭状态共同完成。项目经理需要关注哪些需求仍在待评审、哪些阻塞项影响验收、哪些变更会增加返工。",
            "在课程项目中，进度监控还包括报告进展。正文是否充分、附录是否过多、截图是否可读，都会影响最终提交质量，因此也应纳入项目监控范围。",
        ],
        "人力成本估算": [
            "人力成本以角色工时估算为基础，按产品、前端、后端、测试、项目管理和文档整理分别统计。这样比单一总工时更容易说明成本来源。",
            "对于智考云项目，登录权限、考试流程、监考和报表统计属于较高复杂度模块，需要增加澄清、开发和验收缓冲。报告中的成本估算体现这种差异，而不是平均摊派。",
        ],
        "资源配置计划": [
            "资源配置计划将团队成员能力与工作包匹配。高风险需求优先安排熟悉权限、接口或测试的成员，文档和验收工作安排在报告提交前集中处理。",
            "系统中的资源页展示成员技能、容量、当前负载和推荐分数。PM可以据此解释派工依据，也可以根据真实协作情况调整系统建议。",
        ],
        "成本控制策略": [
            "成本控制策略重点控制返工。范围不清、验收标准缺失和变更影响不明是课程项目最常见的隐性成本来源，因此系统将这些问题前置到评审阶段。",
            "当需求发生变化时，项目经理需要同时更新任务工时、测试范围和报告材料。系统的变更影响分析用于提示返工对象，帮助团队把成本变化讲清楚。",
        ],
        "质量目标": [
            "本项目的质量目标分为三层：需求层要求描述清晰、可量化、可追溯；系统层要求默认项目稳定恢复、页面展示清晰、接口返回正常；报告层要求截图清楚、目录合理、正文充分、附录不过度膨胀。",
            "这些目标直接服务课程提交。智考云项目需要展示40条需求、历史知识库案例、PM行动中心、质量验收中心和最终PDF报告，因此质量目标不仅关注代码是否运行，还关注管理材料是否可用。",
        ],
        "质量审计规则": [
            "质量审计规则用于判断需求是否具备可执行验收条件。系统会检查模糊词、缺少性能指标、异常路径缺失、权限边界不清、数据口径未定义和不可测试表达，并将问题转化为评审队列。",
            "以登录和考试提交为例，需求不能只写“安全登录”或“稳定提交”，还要说明失败提示、超时处理、重复提交、权限校验和日志记录。审计规则的价值就在于把这些隐性问题提前暴露。",
        ],
        "测试覆盖策略": [
            "测试覆盖策略关注从需求到验收的完整链路。每条核心需求至少应有验收标准、正向用例、异常用例和追溯关系；高风险需求还要补充权限、并发、数据一致性或恢复场景。",
            "在智考云项目中，登录、题库导入、智能组卷、进入考试、自动保存、交卷、监考异常和成绩统计都属于必须覆盖的流程。覆盖策略不是简单追求用例数量，而是保证关键业务风险被检查到。",
        ],
        "质量评审机制": [
            "质量评审机制采用“系统识别-PM确认-复验关闭”的流程。系统先给出质量问题和阻塞项，PM判断是否需要业务澄清或技术补充，修改后再进入复验。",
            "质量验收中心把可提交状态、阻塞项、最近结论和下一步动作放在同一页展示。这样项目经理能够快速回答当前项目是否可以提交、还差什么、谁来处理。",
        ],
        "期望与影响分析": [
            "期望与影响分析用于识别不同干系人对项目的关注点。业务方关注考试流程是否完整，开发方关注接口和数据结构，测试方关注验收标准，教师和评审者关注课程管理内容是否完整。",
            "项目经理需要在报告中同时满足这些期望：系统要能跑，页面要清晰，正文要说明项目管理过程，截图要能证明成果，附录只能作为补充材料。",
        ],
        "参与策略": [
            "参与策略根据影响力和关注度确定沟通频率。高影响干系人需要参与范围确认和验收评审，执行角色需要参与任务分解和问题关闭，普通使用者关注结果展示即可。",
            "在本项目中，团队内部采用高频短沟通方式推进界面、报告和验收问题。每次修改后通过脚本检查、浏览器验证和PDF抽页检查形成反馈闭环。",
        ],
        "验收协同机制": [
            "验收协同机制强调PM、开发和测试共同确认交付物。开发保证功能可运行，测试确认验收点覆盖，PM确认内容是否符合课程目标和提交要求。",
            "系统中的PM确认稿、质量验收中心和报告截图共同支撑验收协同。最终提交的不是单一代码仓库，而是代码、演示、截图和项目管理报告组成的交付包。",
        ],
        "沟通渠道": [
            "沟通渠道包括小组讨论、问题清单、项目报告修订记录和工作台中的PM确认状态。重要问题不能只停留在口头交流，需要落到任务、截图或报告章节中。",
            "当发现报告附录过多、正文重复或截图不满足要求时，应作为质量问题进入修订流程，而不是等到提交前才处理。",
        ],
        "会议机制": [
            "会议机制以需求评审会、质量验收会和提交前检查会为主。需求评审会确认范围和验收边界，质量验收会检查页面和接口，提交前检查会确认PDF、截图和团队成员信息。",
            "课程项目会议不需要复杂流程，但每次会议都应产出结论、待办和责任人。报告中的过程记录模板用于说明这种管理机制。",
        ],
        "信息发布规则": [
            "信息发布规则要求关键结论统一出口。项目名称、团队成员、默认案例、需求数量、历史案例数量和运行地址要在界面、README和报告中保持一致。",
            "如果代码、页面和报告说法不一致，评审者会难以判断项目状态。因此本项目把报告生成、截图采集和文本检查纳入最终发布流程。",
        ],
        "沟通智能化辅助": [
            "沟通智能化辅助主要体现在澄清问题生成和PM行动中心。系统会根据需求问题提出可直接询问业务方的问题，并把下一步动作集中展示给项目经理。",
            "这可以减少沟通准备时间。项目经理不需要从头整理会议议题，而是围绕系统识别出的范围、质量、风险和验收问题组织讨论。",
        ],
        "风险矩阵": [
            "风险矩阵按照概率和影响两个维度组织项目风险。概率来自模糊需求、审计问题和历史相似案例，影响来自权限安全、考试流程、数据一致性、监考异常和成绩统计等业务关键点。",
            "高概率高影响风险需要优先澄清和增加验收覆盖；低影响风险可以进入常规跟踪。这样项目经理能够把有限时间投入到最可能影响提交质量的事项上。",
        ],
        "风险应对措施": [
            "风险应对措施包括规避、缓解、转移和接受四类。对范围不清风险，采用澄清和量化；对质量风险，采用验收标准和测试用例；对报告风险，采用截图检查和PDF视觉QA。",
            "智考云项目最需要缓解的是需求描述不清、页面展示不够PM化、报告结构不合理和截图不可读。每项风险都要有处理动作，而不是只写风险名称。",
        ],
        "风险监控闭环": [
            "风险监控闭环由识别、登记、处理、复验和关闭组成。系统把风险项放入评审队列和行动中心，PM根据阻塞程度安排处理顺序。",
            "当风险处理完成后，需要通过页面验收、接口返回、报告检索或PDF抽页来验证。没有验证的风险不能视为关闭。",
        ],
        "影响范围识别": [
            "影响范围识别用于判断需求变化会影响哪些模块、任务、测试用例、验收标准和报告内容。系统通过版本对比将新增、删除、修改需求单独列出，并估算返工工时。",
            "在智考云项目中，登录权限、考试提交、监考和报表字段的变化往往会同时影响前端页面、后端接口、测试验收和文档说明，因此必须由PM统一评估。",
        ],
        "返工估算": [
            "返工估算不是简单给一个数字，而是说明变化来自哪里。新增需求增加开发和测试工时，删除需求减少范围但可能影响文档，修改需求需要重新评审验收标准和测试范围。",
            "系统输出返工估算后，PM需要结合团队容量和里程碑判断是否纳入当前迭代。这样变更控制才与进度和成本管理真正关联。",
        ],
        "度量指标": [
            "度量指标包括需求总数、待评审数量、高风险数量、范围不清数量、预估工时、测试覆盖率、历史案例数量、阻塞项和质量验收状态。它们共同构成PM行动中心。",
            "这些指标用于判断项目是否具备提交条件。比如需求数量正常但质量阻塞未处理，或者截图存在裁切，即使系统能运行也不应直接提交。",
        ],
        "测试环境": [
            "测试环境包括本地Python虚拟环境、Uvicorn服务、Chrome浏览器、SQLite数据库、截图采集脚本、LaTeX编译环境和PDF渲染检查工具。测试目标是确认工作台和报告生成链路都稳定。",
            "环境检查不只看服务是否启动，还要看默认项目能否恢复、页面是否无横向滚动、八个标签是否可打开、报告图片是否存在、PDF是否能成功编译。",
        ],
        "功能验收": [
            "功能验收围绕PM工作台的核心流程展开：打开默认项目、查看总览行动中心、进入范围评审、查看计划和资源、执行质量检查、查看变更影响、查看历史依据并导出交付物。",
            "通过标准是页面内容清晰、指标正确、没有恢复中卡住、没有空需求状态、没有与PM场景无关的技术演示词，并且关键截图能进入最终报告。",
        ],
        "接口验收": [
            "接口验收重点检查服务健康、项目列表、默认项目详情、团队画像、知识库案例、分析快照保存和质量记录读取。接口返回要稳定，且不能把旧数据或技术演示词重新带回页面。",
            "本项目通过/api/health确认服务状态，通过/api/projects确认默认智考云项目含40条需求和31条评审项，通过图片引用检查确认报告中的截图文件全部存在。",
        ],
        "验收标准": [
            "验收标准分为系统验收和报告验收两类。系统验收要求工作台能够稳定展示八个PM标签页，报告验收要求PDF目录清晰、正文充分、截图可读、附录适量、团队成员信息正确。",
            "最终提交前必须同时通过源码语法检查、浏览器页面检查、报告旧词检索、图片引用检查、PDF编译和关键页视觉QA。只有这些证据都成立，才能认为项目达到可提交状态。",
        ],
        "创新点总结": [
            "项目创新点在于把需求分析、质量审计、组织过程资产、任务拆解、派工建议和报告生成放到同一条PM工作流中。系统不只是生成文本，而是帮助项目经理组织项目管理活动。新增单条需求评估模块进一步把“需求质量判断”做成可复核、可替换、可沉淀的数据结构。",
            "另一个创新点是保留PM确认环节。系统可以提供初稿和建议，但最终交付物由PM修订和确认，既体现智能辅助效率，也符合项目管理责任边界。",
        ],
        "不足分析": [
            "当前系统仍然是课程设计版本，历史案例主要为模拟数据，派工模型采用规则评分，尚未接入真实企业任务系统和缺陷系统。部分算法解释仍依赖规则和模板，智能化程度可以继续提升。",
            "报告层面也需要避免过度依赖附录和模板。最终版本应把主要分析写入正文，附录只保留必要清单、接口验收和过程记录模板，确保报告结构更符合提交要求。",
        ],
        "后续计划": [
            "后续计划包括接入真实项目过程数据、扩展团队协作权限、支持Word导出、增加图表化进度跟踪、完善缺陷管理接口和引入更细粒度的风险预测模型。",
            "模型路线建议优先把需求质量评估做深：先使用当前通用模型和本地规则积累PM修订数据，再用智考云需求样本、公开需求数据和PM反馈构造训练集，后续接入ReqEval-Qwen微调模型。质量验收中心也可继续与代码仓库、测试平台和项目管理工具连接，使PM看到持续更新的项目状态。",
        ],
        "SQLite数据层设计": [
            "本次升级将平台的数据层从纯前端缓存扩展为本地SQLite库，保存项目档案、历史知识案例、团队成员、成员历史绩效和PM派工修订记录。SQLite不需要额外数据库服务，适合课程设计演示，也能体现真实项目管理平台中的过程资产沉淀思想。",
            "数据表包括projects、knowledge_cases、team_members、member_history和assignment_overrides。项目经理切换项目后，PRD、分析结果、变更记录、Kanban状态和PM确认记录互不串数据，使平台从单次Demo升级为多项目工作区。",
        ],
        "模拟历史数据": [
            "由于课程设计没有大量真实企业历史数据，系统提供可重复初始化的模拟数据。模拟数据包含校园空间预约系统、图书馆座位预约系统、报表与权限管理系统三个项目，以及历史需求、历史变更、历史缺陷、测试资产、风险案例和会议纪要等案例。",
            "这些模拟数据在报告和演示中会明确标注为课程设计验证数据。它们的作用不是伪装成真实企业数据，而是验证知识库检索、变更影响评分和系统派工建议是否能够围绕项目管理闭环正常运转。",
        ],
        "历史知识库检索增强": [
            "历史知识库检索增强是本项目区别于普通大语言模型分析工具的重要设计。系统不仅检索Markdown质量规范和测试模板，还会从SQLite历史案例中按需求文本、模块、关键词和风险类型召回相似案例，并把相似度、历史影响、返工工时和建议动作注入后续分析。",
            "这样生成的验收标准、测试用例、风险矩阵和PM建议具有更强的证据基础。项目经理在评审时可以说明某条建议来自相似历史缺陷或历史变更，而不是完全依赖大模型的主观生成。",
        ],
        "多项目工作区": [
            "多项目工作区模拟了真实项目经理同时管理多个项目的场景。侧边栏提供项目选择、新建项目和初始化模拟数据入口，分析结果与当前项目绑定保存，切换项目后能恢复对应项目的需求文档和分析快照。",
            "该设计增强了平台的产品完整度：它不再只是一次性PRD分析页面，而是可以沉淀不同项目过程资产的轻量项目管理平台，为后续接入真实Jira、Wiki或缺陷系统留下接口边界。",
        ],
        "成员档案管理": [
            "团队成员档案包括姓名、角色、技能、周容量、当前负载、经验等级和历史质量评分。系统用成员画像替代简单的“随机分配负责人”，使任务拆解能够与人的能力结构发生关联。",
            "在项目管理意义上，成员档案支撑资源计划和责任分配。PM可以根据成员负载和技能差异调整系统推荐结果，避免关键任务长期集中在少数成员身上。",
        ],
        "历史绩效画像": [
            "成员历史绩效记录包括历史任务类型、模块、估算工时、实际工时、缺陷数和质量结果。派工模型会统计成员是否做过相似模块、历史缺陷是否较少、质量评分是否稳定，从而形成能力画像。",
            "该设计体现智能项目管理中的数据驱动思想：任务分配不只看当前角色，也参考历史表现。对于权限、安全、接口和高风险需求，系统会更倾向推荐有相似经验且质量评分较高的成员。",
        ],
        "派工评分模型": [
            "系统派工建议采用规则评分模型，评分因素包括技能匹配、历史相似任务、当前负载、历史质量和高风险经验。系统默认不额外调用智能生成服务，保证没有外部服务配置时也能演示团队能力画像和派工建议。",
            "推荐结果包含推荐负责人、候选人排序、推荐分、理由、风险提示和预计工时。前端展示负载热力和候选人分数，帮助PM解释为什么某个任务应该交给某个成员。",
        ],
        "PM确认与覆盖": [
            "系统坚持PM确认优先原则。派工结果只是建议，项目经理可以修改负责人、工时、优先级和备注，并保存为PM修订稿或标记为PM已确认。",
            "导出Markdown或Excel时优先采用PM确认版，同时保留系统原始建议作为人机协同证据。这种设计既体现智能辅助效率，也符合项目经理对项目计划和团队分工承担最终责任的管理原则。",
        ],
        "版本对比流程": [
            "版本对比功能面向需求变更控制。项目经理在侧边栏输入旧版PRD和新版PRD后，系统优先按需求编号匹配，其次按文本相似度识别新增、删除、修改和未变化需求，并形成变更影响摘要。",
            "该功能把变更请求从“人工读文档找差异”转化为“系统输出影响清单”。输出结果包括受影响任务、验收标准、测试用例、风险等级和返工工时，可直接进入变更评审会议。",
        ],
        "系统初稿与PM确认": [
            "系统明确区分系统初稿与PM确认版。大模型生成的验收标准、测试用例、任务拆解、风险应对和报告素材只是初稿，项目经理可以在可编辑交付物中心中修改、保存并标记确认。",
            "导出Markdown报告时优先使用PM修订稿，同时保留系统初稿作为人机协同证据。这样既体现智能辅助效率，也保留项目经理对交付物质量和范围边界的最终责任。",
        ],
        "评审闭环Kanban": [
            "评审闭环Kanban将需求状态划分为待评审、待澄清、已补全、已生成产物和PM已确认五列。每张需求卡片展示风险等级、需求编号和下一步动作，项目经理可以通过按钮推进状态。",
            "该设计把需求评审从一次性文本输出转化为可监控的流程。课堂演示时可以清楚说明：系统先识别问题，PM再组织澄清，系统生成补全需求，最后由PM确认进入交付。",
        ],
        "澄清问题补全": [
            "当需求中出现快速、稳定、实时、大量、友好、安全等模糊词时，系统生成项目经理可在评审会上直接提问的澄清问题。PM填写业务方回答后，系统通过/api/refine生成补全后的需求文本。",
            "没有智能生成接口时，系统使用规则模板补全；配置智能生成接口后，系统生成更自然的改写稿。无论使用哪种模式，补全文本都强调量化指标、异常场景和验收边界。",
        ],
        "可编辑交付物": [
            "可编辑交付物中心提供左右对照：左侧为系统初稿，右侧为PM修订版。支持验收标准、测试用例、任务拆解、风险应对、补全需求和报告素材等交付物类型。",
            "该功能解决了普通大语言模型 Demo常见的“生成后不可控”问题。项目经理可以把系统输出转化为团队正式交付物，并通过确认状态记录评审闭环。",
        ],
        "版本对比界面": [
            "版本对比界面展示旧版PRD、新版PRD、变更统计、返工工时和变更条目。不同状态使用颜色区分，项目经理能够在短时间内判断变更是否影响当前迭代范围。",
            "在项目管理意义上，该界面对应变更控制、范围控制和成本控制。它把需求变更的影响对象提前暴露，降低后续开发和测试阶段的隐性返工。",
        ],
        "评审闭环界面": [
            "评审闭环界面同时展示Kanban状态和澄清问题补全结果。PM可以看到哪些需求仍需业务确认，哪些需求已经补全，哪些需求可以进入生成验收标准和测试用例阶段。",
            "该界面符合人机交互设计中“状态可见、动作明确、反馈及时”的原则。项目经理不需要在多个页面之间跳转，即可完成需求评审、澄清和确认。",
        ],
        "PM确认与导出": [
            "PM确认与导出功能使系统从智能生成工具升级为项目管理交付平台。PM修订稿保存后，导出报告会优先采用确认版内容，同时记录Kanban状态、澄清处理记录和版本变更分析。",
            "这部分功能能直接服务课程提交材料：演示Demo体现智能化能力，Markdown导出体现过程资产，LaTeX报告则把项目管理计划、执行监控和后期升级说明系统化呈现。",
        ],
    }
)


PARAGRAPH_BANK.update(
    {
        "建设价值": [
            "本项目的建设价值体现在三个层面：对课程设计而言，它把软件项目管理知识转化为可运行、可展示、可验证的系统；对项目经理而言，它把需求评审、计划编制、质量验收和报告提交连接成一条工作流；对团队协作而言，它减少了需求理解、任务分配和验收口径之间的断点。",
            "智考云案例包含登录、题库、组卷、考试、监考、阅卷和报表等多个模块，天然适合展示需求复杂度、接口依赖、质量风险和变更影响。通过该案例，报告能够说明系统不是简单页面展示，而是围绕真实PM关心的问题组织管理信息。",
        ],
        "范围边界与本期交付": [
            "本期交付聚焦项目经理最常使用的核心能力：PRD输入、需求抽取、质量审计、验收标准、测试用例、任务拆解、WBS、甘特图、风险矩阵、变更影响、团队派工、质量验收和报告导出。这些功能共同覆盖从需求进入项目到最终提交材料的主流程。",
            "范围边界的设定遵循课程项目可落地原则。系统不把真实学校认证、企业级权限审批、多租户隔离和第三方平台深度集成作为本期必交内容，而是把它们列为后期升级方向，保证当前版本稳定可演示。",
        ],
        "非功能与排除范围": [
            "非功能目标主要包括页面清晰、默认项目可恢复、接口返回稳定、截图可读、报告可编译和关键验收步骤可复现。对于课堂提交而言，这些目标比追求复杂企业级架构更重要，因为最终评审首先会关注系统能否稳定展示PM工作台和报告能否直接提交。",
            "排除范围并不等于忽略扩展性。报告在后期升级章节说明了认证、权限、真实任务系统、缺陷系统和企业知识库的接入方向；当前版本则通过本地SQLite、项目快照和过程资产保存，为后续扩展留下清晰边界。",
        ],
        "角色职责与协作机制": [
            "角色职责按小组课程项目规模划分：项目经理统筹范围、计划、风险、质量和最终报告；成员围绕需求整理、页面验证、截图检查、测试验收和材料完善协作。这样的职责矩阵能够解释每项工作由谁负责、产出什么、如何验收。",
            "协作机制以短周期评审为主。每次界面或报告调整后，团队需要检查默认项目加载、八个PM标签页、质量验收中心、报告图片和PDF关键页，确保系统功能与提交材料同步更新。",
        ],
        "验收标准与测试追溯": [
            "验收标准与测试追溯是需求分析结果能否被PM采纳的关键。系统需要把每条需求关联到质量问题、澄清问题、验收条件、测试步骤、风险等级和任务安排，使需求不再只是文本描述，而是可以被计划和验收管理的对象。",
            "在智考云项目中，考试提交、权限校验、异常提示和报表导出等需求都需要明确触发条件、成功标准、失败处理和数据口径。报告通过追溯图和界面截图说明这些信息如何进入PM决策，而不是只在最后生成一份测试清单。",
        ],
        "历史知识库与多项目工作区": [
            "历史知识库用于模拟组织过程资产沉淀，保存历史需求、变更、缺陷、测试资产、风险案例和会议纪要。系统根据当前需求召回相似案例，为PM提供风险提示、返工估算和验收建议。",
            "多项目工作区解决一次性演示页面的问题。项目经理可以在不同项目之间切换，PRD、分析快照、Kanban状态、PM确认记录和历史依据互不串数据，使平台更接近真实PM同时管理多个项目的工作方式。",
        ],
        "前端交互与信息层级": [
            "前端交互围绕PM的扫描习惯设计：先看项目健康度和行动中心，再进入范围、计划、资源、质量、变更和依据等标签。页面避免把底层执行细节放在默认视图中，优先展示PM需要立即判断的风险、阻塞项和下一步动作。",
            "信息层级上，顶部卡片用于状态判断，中部面板用于处理任务，下方或侧边区域用于查看依据和产物。这样设计后，界面更像真实项目管理平台，而不是把技术能力堆成多个功能面板。",
        ],
        "数据流与项目快照": [
            "数据流从PRD输入开始，经过需求抽取、质量审计、组织过程资产检索、计划与风险分析、PM修订确认，最终形成报告素材。每一步都保留项目快照，避免刷新页面后出现需求数量归零或行动中心为空的情况。",
            "项目快照不仅服务页面恢复，也服务报告生成和验收复查。最终PDF中的截图、指标和文字应能与系统当前项目状态对应，确保提交材料不是脱离系统运行状态的静态拼接。",
        ],
        "PM确认与可编辑交付物": [
            "PM确认与可编辑交付物体现人机协同边界。系统生成验收标准、测试用例、任务、风险和报告素材后，项目经理可以在右侧修订稿中调整文字、负责人、工时、优先级和备注，再保存为团队确认版。",
            "导出材料时优先采用PM确认版，同时保留系统初稿作为过程证据。这样的设计既提升生成效率，也避免把未经评审的自动结果直接变成正式交付物。",
        ],
        "WBS与阶段计划": [
            "WBS与阶段计划把智考云需求拆解为需求澄清、架构设计、前后端实现、测试验收和报告提交等阶段。每个阶段都需要明确工作包、负责人、预计工时、交付物和检查点。",
            "系统根据需求数量、风险等级和接口复杂度生成阶段计划初稿，PM再结合团队容量调整排期。报告中展示WBS和甘特图截图，是为了说明项目计划来自需求分析结果，而不是单独填写的模板。",
        ],
        "进度估算与里程碑": [
            "进度估算以任务工时和阶段依赖为基础。高风险需求、接口联调任务和质量阻塞项会影响阶段时长，PM需要在甘特图中关注里程碑是否被延期，以及哪些任务需要提前澄清或增加测试。",
            "里程碑设置包括需求范围确认、核心功能完成、质量验收通过、报告PDF定稿和最终提交。每个里程碑都对应可检查证据，避免进度计划只停留在日期表述。",
        ],
        "成本估算与预算控制": [
            "成本估算以人力成本为核心，按照角色工时、返工工时和风险缓冲折算。课程项目可采用统一人日成本进行说明，从而把需求数量、任务复杂度和变更影响转化为可解释的预算来源。",
            "预算控制重点关注范围变更和质量返工。若某条需求在评审后新增异常场景或接口约束，系统会提示受影响任务和返工工时，PM据此判断是否调整迭代计划。",
        ],
        "资源配置与成员画像": [
            "资源配置不只填写负责人姓名，还要考虑技能、周容量、当前负载和历史质量评分。系统通过成员画像展示每个成员适合的任务类型和负载情况，帮助PM避免关键任务集中在单一成员身上。",
            "在课程项目中，成员画像采用模拟数据和规则评分实现，但管理意义是真实的：任务分配应当有理由、有负载约束、有PM确认，而不是简单平均分配。",
        ],
        "派工评分与PM覆盖": [
            "派工评分综合技能匹配、相似任务经验、当前负载、历史质量和高风险处理能力。系统给出推荐负责人和候选人排序后，PM可以覆盖建议，修改工时和备注，并保存为确认结果。",
            "PM覆盖机制保证最终责任清晰。智能建议提供参考，最终计划由项目经理确认；报告也会把这一点写入资源管理章节，体现智能辅助与管理责任的区分。",
        ],
        "计划监控指标": [
            "计划监控指标包括预估工时、阶段完成率、阻塞任务、高风险需求、范围不清项、派工负载和质量验收状态。PM通过这些指标判断项目是否需要调整排期、补充资源或组织专项评审。",
            "系统中的控制视图和行动中心把这些指标集中展示，使计划管理从静态甘特图扩展为持续监控过程。报告通过截图说明PM如何从指标进入具体行动。",
        ],
        "质量目标与审计规则": [
            "质量目标包括需求可理解、验收可执行、测试可追溯、风险可管理和报告可提交。审计规则用于识别模糊词、缺少量化指标、异常场景不足、非功能要求缺失和依赖不清等问题。",
            "这些规则的价值在于把质量控制提前到需求阶段。PM在开发前就能看到哪些需求需要澄清，哪些需求会影响测试覆盖，哪些需求可能成为后续阻塞项。",
        ],
        "测试覆盖与验收标准": [
            "测试覆盖围绕功能路径、异常路径、权限边界、数据口径和非功能要求展开。验收标准必须能回答“什么条件下算通过”，不能停留在“页面友好、系统稳定”等不可验证描述。",
            "系统生成的验收标准和测试用例需要与需求编号、证据来源和质量问题关联。报告通过追溯图和生成产物截图说明覆盖关系，确保测试内容服务项目验收。",
        ],
        "系统与接口验收": [
            "系统验收检查默认项目是否能恢复、PM行动中心是否显示、八个标签页是否可打开、页面是否无横向滚动、质量验收中心是否给出可提交判断。接口验收检查服务健康、项目列表、团队画像、历史案例和PM修订记录是否稳定返回。",
            "这些验收项直接关系最终提交可信度。即使系统功能较多，只要默认项目加载失败、截图缺失或报告编译失败，就不能认为项目已经完成。",
        ],
        "报告提交验收": [
            "报告提交验收包括目录结构、正文充实度、图片清晰度、附录数量、团队成员信息、敏感技术词清理、图片引用检查、PDF编译和关键页视觉检查。报告质量与系统质量同等重要。",
            "本次完善将正文大章压缩、小节合并、截图重新分配，并加入自绘管理流程图，目的就是让最终PDF更像一份完整项目管理报告，而不是技术演示材料集合。",
        ],
        "干系人识别与期望管理": [
            "干系人包括项目经理、产品、业务负责人、开发、测试和课程评审者。不同干系人的期望不同：业务方关注范围和验收，技术方关注接口和实现风险，测试方关注覆盖和可验证性，评审者关注课程要求是否完整。",
            "期望管理需要把这些关注点转化为沟通议题和确认记录。系统中的沟通矩阵、澄清问题和PM确认状态共同承担这一职责。",
        ],
        "沟通渠道与会议机制": [
            "沟通渠道包括需求评审、计划同步、质量复验、变更评审和报告检查。每类沟通都应有明确输入、输出和责任人，避免会议结束后只有口头结论。",
            "会议机制采用短周期闭环：发现问题后进入评审队列，PM组织澄清，系统补全需求或更新计划，最后由PM确认并在报告中形成过程证据。",
        ],
        "风险识别与风险矩阵": [
            "风险识别从需求质量、接口依赖、安全权限、数据一致性、非功能指标和变更频率等维度展开。系统根据概率和影响度生成风险矩阵，帮助PM区分优先处理对象。",
            "风险矩阵不是展示用图表，而是行动入口。高概率高影响需求需要优先澄清、补充验收标准、增加测试覆盖，必要时调整排期和资源。",
        ],
        "版本对比与影响范围": [
            "版本对比用于识别旧版和新版PRD之间的新增、删除、修改和未变化需求。系统进一步给出受影响任务、验收标准、测试用例、风险等级和返工工时。",
            "影响范围分析让变更评审有依据。PM可以判断某项变更是进入当前迭代、延后处理，还是需要业务方重新确认范围和优先级。",
        ],
        "返工估算与变更决策": [
            "返工估算从开发、测试、文档和评审四类工作量计算，避免只给出模糊判断。新增需求增加实现和验收成本，修改需求会影响已确认标准，删除需求也可能带来文档和计划调整。",
            "变更决策需要结合里程碑、团队容量、风险等级和验收状态。系统给出建议后，最终仍由PM确认是否采纳，并在过程记录中留下依据。",
        ],
        "PM行动中心": [
            "PM行动中心把本周推动事项、需要拍板的问题、验收交付关注点和风险提示集中展示。它的作用是让项目经理进入系统后先看到需要处理的管理动作，而不是先阅读大量底层执行信息。",
            "行动中心中的任务来自需求质量、计划进度、风险矩阵、资源派工和质量验收等多个模块。这样PM可以从一个入口进入范围澄清、变更评审、资源调整或报告检查。",
        ],
        "可编辑交付物与PM导出": [
            "可编辑交付物中心把系统初稿和PM修订稿并排展示，支持验收标准、测试用例、任务拆解、风险应对和报告素材的确认。PM导出时优先采用确认稿，保证提交材料经过人工把关。",
            "这一流程使系统从生成工具变成项目管理工作台。生成结果只有经过PM修订、保存和确认，才进入正式报告和团队交付物。",
        ],
        "度量指标与执行记录": [
            "度量指标包括需求总数、待评审数量、高风险数量、范围不清项、预估工时、测试覆盖率、历史案例数量、阻塞项和质量验收状态。执行记录则保留澄清、修订、确认和导出等关键动作。",
            "这些指标和记录共同构成PM监控依据。报告正文展示它们，是为了证明项目实施过程可追踪，而不是只在最后给出结果。",
        ],
        "运行环境与启动步骤": [
            "运行环境包括Windows系统、Python虚拟环境、Uvicorn服务、本地SQLite数据、浏览器和LaTeX编译环境。系统采用轻量部署方式，适合课程演示和答辩现场复现。",
            "启动步骤包括安装依赖、启动后端服务、打开项目经理工作台、确认默认智考云项目恢复、检查八个PM标签页和导出报告。若智能生成服务未配置，系统仍可通过本地规则模式完成主要演示。",
        ],
        "示例数据与PRD样例": [
            "示例数据包括智考云在线考试系统PRD、历史案例、团队成员画像和过程资产。PRD样例覆盖登录、题库、考试、监考、阅卷、报表、权限和非功能要求，足以支撑范围、质量、风险和变更分析。",
            "这些数据作为课程设计验证数据使用。报告中会明确它们用于演示系统流程和管理方法，不将模拟历史案例包装为真实企业数据。",
        ],
        "知识库与历史案例": [
            "知识库包含需求质量规范、测试模板和历史项目案例。质量规范用于识别模糊描述，测试模板用于生成可执行步骤，历史案例用于提供风险提示和返工参考。",
            "历史案例的意义在于形成组织过程资产。PM在评审时可以引用相似案例说明为什么某个需求需要补充验收边界，或者为什么某类变更会带来额外返工。",
        ],
        "模型算法现状": [
            "当前算法采用规则审计、关键词检索、历史案例召回和智能生成服务相结合的方式。规则部分保证稳定性，历史案例提供依据，生成服务提升自然语言表达质量。新增需求评估接口采用固定输出契约，当前可由通用模型或本地规则完成评估。",
            "课程设计版本优先强调可解释和可复现，因此没有把复杂模型训练作为本期交付前提。后续可以将单条需求质量评估模块替换为ReqEval-Qwen微调模型，前端和报告仍复用同一套字段结构，避免因模型替换重做业务流程。",
        ],
        "后期升级路线": [
            "后期升级可以从数据、协作、集成和模型四个方向推进。数据方面接入真实项目历史；协作方面加入权限和多人确认；集成方面连接任务、缺陷和代码系统；模型方面引入更强的相似案例检索和工期预测。",
            "升级路线服务真实PM场景，但不替代本期交付。本期重点仍是保证项目经理工作台稳定、报告结构清晰、正文充分、截图和图表满足提交要求。",
        ],
    }
)


def build_main_sections() -> str:
    diagram_sections = {
        1: [pm_closed_loop_diagram()],
        3: [traceability_diagram()],
        4: [system_architecture_diagram()],
        6: [quality_gate_diagram()],
    }
    figure_sections = {
        1: [
            ("demo_dashboard.png", "智考云项目经理工作台顶部项目状态与健康度", r"0.94\textwidth", r"0.34\textheight"),
            ("demo_metrics.png", "项目健康度、风险、评审队列、覆盖率和证据数指标", r"0.94\textwidth", r"0.30\textheight"),
            ("demo_pm_action_center.png", "PM行动中心：本周推动、拍板事项与验收交付关注", r"0.94\textwidth", r"0.42\textheight"),
        ],
        3: [
            ("demo_reqeval_panel.png", "需求质量评估：质量分、主要问题和澄清建议", r"0.94\textwidth", r"0.42\textheight"),
            ("demo_rag_graph.png", "决策依据流：需求、可引用依据、PM影响和交付判断", r"0.86\textwidth", r"0.34\textheight"),
            ("demo_rag_outputs.png", "决策依据、审计对照与依据卡片", r"0.88\textwidth", r"0.46\textheight"),
            ("demo_output_panel.png", "验收标准、检查项与追溯矩阵生成产物", r"0.90\textwidth", r"0.46\textheight"),
        ],
        5: [
            ("demo_plan_center.png", "WBS、甘特图与计划控制中心", r"0.94\textwidth", r"0.48\textheight"),
            ("demo_wbs_panel.png", "WBS阶段计划与工作量占比", r"0.88\textwidth", r"0.42\textheight"),
            ("demo_gantt_panel.png", "甘特图排期与里程碑展示", r"0.88\textwidth", r"0.38\textheight"),
            ("demo_control_tower.png", "挣值、预算超支概率与工时区间预警", r"0.94\textwidth", r"0.38\textheight"),
            ("demo_assignment_center.png", "团队能力画像与派工中心总览", r"0.94\textwidth", r"0.50\textheight"),
            ("demo_team_profile.png", "成员技能、容量和模拟排入负载画像", r"0.92\textwidth", r"0.34\textheight"),
            ("demo_assignment_table.png", "推荐负责人、候选人排序与PM可编辑派工", r"0.92\textwidth", r"0.44\textheight"),
        ],
        6: [
            ("demo_pm_decision.png", "PM决策视图：评审队列、任务拆解、风险矩阵与澄清问题", r"0.94\textwidth", r"0.50\textheight"),
            ("demo_quality_center.png", "质量验收中心：验收准备、阻塞项和下一步动作", r"0.94\textwidth", r"0.50\textheight"),
            ("demo_quality_decision.png", "质量验收决策摘要：是否可提交、阻塞项与复验动作", r"0.88\textwidth", r"0.22\textheight"),
        ],
        7: [
            ("demo_risk_matrix.png", "概率影响风险矩阵局部截图", r"0.82\textwidth", r"0.36\textheight"),
            ("demo_version_compare.png", "需求版本对比与变更影响分析总览", r"0.94\textwidth", r"0.48\textheight"),
            ("demo_version_compare_detail.png", "新增、删除、修改需求及返工工时明细", r"0.90\textwidth", r"0.44\textheight"),
        ],
        8: [
            ("demo_collab_dashboard.png", "范围评审与人机协同闭环总览", r"0.94\textwidth", r"0.48\textheight"),
            ("demo_kanban_refine.png", "评审闭环Kanban与澄清问题补全总览", r"0.94\textwidth", r"0.48\textheight"),
            ("demo_kanban_board.png", "待评审、待澄清、已补全、已生成产物、PM已确认Kanban", r"0.94\textwidth", r"0.42\textheight"),
            ("demo_review_queue.png", "待评审需求队列与PM下一步动作", r"0.88\textwidth", r"0.40\textheight"),
            ("demo_refine_panel.png", "澄清问题到补全需求的人机协同面板", r"0.88\textwidth", r"0.38\textheight"),
            ("demo_editable_center.png", "系统初稿与PM修订版可编辑交付物中心", r"0.94\textwidth", r"0.46\textheight"),
            ("demo_editable_detail.png", "PM修订稿、保存修订与标记确认局部截图", r"0.88\textwidth", r"0.38\textheight"),
        ],
        9: [
            ("demo_multi_project_workspace.png", "多项目工作区、项目切换与模拟数据初始化入口", r"0.72\textwidth", r"0.54\textheight"),
            ("demo_history_evidence.png", "组织过程资产相似案例检索与PM可引用结论", r"0.92\textwidth", r"0.42\textheight"),
        ],
    }
    parts: list[str] = []
    for index, (title, subs) in enumerate(SECTION_PLAN, 1):
        parts.append(section(title))
        for text in section_intro(title):
            parts.append(para(text))
        for diagram in diagram_sections.get(index, []):
            parts.append(diagram)
        figures = figure_sections.get(index, [])
        for fig_index, figure in enumerate(figures):
            parts.append(figure_block(*figure))
            if (index in {3, 5, 8} and fig_index in {1, 3}) or (index == 6 and fig_index == 1):
                parts.append(r"\clearpage" + "\n")
        if index in {2, 8}:
            parts.append(collaboration_table())
        for sub in subs:
            parts.append(subsection(sub))
            for text in paragraphs_for(title, sub):
                parts.append(para(text))
            parts.append(itemize(management_items(title, sub)))
        if index in {2, 5, 6, 7, 9}:
            parts.append(management_table())
        parts.append(r"\clearpage" + "\n")
    return "".join(parts)


def appendix() -> str:
    rows = [
        ("PRD输入", "支持示例文档、文本导入、旧版/新版PRD对比", "提供统一需求入口"),
        ("需求审计", "检测模糊词、量化指标和异常场景", "提前控制需求质量"),
        ("决策依据", "检索质量规范、测试模板和历史案例", "降低依据不足风险"),
        ("验收标准生成", "生成结构化验收标准", "打通需求到验收"),
        ("测试用例", "生成可执行测试步骤并关联证据", "支持质量保证"),
        ("PM驾驶舱", "展示健康度、风险、工作量和覆盖率", "支持项目监控"),
        ("评审闭环Kanban", "跟踪待评审、待澄清、已补全、PM已确认", "形成评审闭环"),
        ("澄清补全", "PM填写业务回答后生成补全需求", "减少范围不清和返工"),
        ("可编辑交付物", "系统初稿与PM修订版对照编辑", "保证交付物可确认"),
        ("版本对比", "识别新增、删除、修改和返工工时", "支持变更控制"),
        ("WBS与甘特图", "自动生成阶段计划", "支持进度管理"),
        ("沟通矩阵", "生成干系人沟通策略", "支持期望管理"),
    ]
    parts = [
        appendix_section("附录A：核心功能清单"),
        r"\begin{longtable}{p{0.22\textwidth}p{0.34\textwidth}p{0.30\textwidth}}",
        r"\toprule",
        r"模块 & 功能 & 项目管理意义\\",
        r"\midrule",
    ]
    parts.extend(
        f"{escape_latex(a)} & {escape_latex(b)} & {escape_latex(c)}\\\\"
        for a, b, c in rows
    )
    parts.extend([r"\bottomrule", r"\end{longtable}", r"\clearpage"])
    parts.append(appendix_section("附录B：后期完善升级说明"))
    parts.append(
        para(
            "后期可从技术、环境、数据、模型和界面五个方向继续升级。技术方面，可以将当前本地知识库替换为向量数据库，加入文档切片、语义召回和重排序模型。环境方面，可以提供容器化部署脚本和一键启动脚本。数据方面，可以建设高质量PRD、验收标准、测试用例、历史缺陷和历史变更数据集。模型方面，可以引入更严格的示例约束、评审助手、任务工期预测模型和风险传播模型。界面方面，可以加入多人协作、权限控制、Word/PDF一键导出和真实任务系统集成。"
        )
    )
    parts.append(
        para(
            "本项目当前版本已能够满足课程设计演示要求，后续若进入真实团队场景，建议接入任务管理、提交记录、缺陷管理系统和企业知识库，使智能项目管理从演示系统扩展为真实项目管理辅助平台。"
        )
    )
    parts.append(collaboration_table())
    parts.append(r"\clearpage" + "\n")
    parts.append(appendix_section("附录C：接口与测试清单"))
    parts.append(
        para(
            "本附录列出系统演示和验收时需要重点检查的后端接口、输入输出和测试要点。接口设计遵循轻量化原则，不引入数据库和复杂登录权限，保证课堂演示稳定，同时保留后续接入企业知识库、Jira和权限系统的扩展空间。"
        )
    )
    api_rows = [
        ("/api/health", "检查服务状态、智能生成服务配置状态和模型名称", "启动后应返回ok=true；不暴露接口密钥"),
        ("/api/sample", "返回复杂PRD示例", "示例应覆盖权限、接口、导出、非功能、异常场景"),
        ("/api/analyze", "完成需求抽取、审计、证据增强检索、验收标准、测试用例和PM分析", "无智能生成服务时可走规则模式；有智能生成服务时生成质量更自然"),
        ("/api/compare", "对旧版/新版PRD做版本差异和变更影响分析", "识别新增、删除、修改、未变化需求并估算返工"),
        ("/api/refine", "根据澄清问题和PM回答生成补全需求", "输出应包含量化指标、异常场景和验收边界"),
        ("/api/projects", "返回本地SQLite中的项目列表", "项目切换后分析结果和过程资产互不串数据"),
        ("/api/projects/create", "创建新的项目档案", "新项目应能独立保存PRD、分析快照和PM修订记录"),
        ("/api/mock-data/reset", "重置课程设计模拟项目、历史案例和团队数据", "应生成3个项目、50条左右历史案例和8名成员"),
        ("/api/team", "返回团队成员能力画像", "包含角色、技能、周容量、当前负载和质量评分"),
        ("/api/knowledge-cases", "返回历史知识库案例", "包含历史需求、变更、缺陷、测试资产、风险案例和会议纪要"),
        ("/api/assignments/override", "保存PM对系统派工建议的修订或确认", "刷新或重新分析后PM确认版仍应优先展示"),
    ]
    parts.extend(
        [
            r"\begin{longtable}{p{0.24\textwidth}p{0.32\textwidth}p{0.32\textwidth}}",
            r"\toprule",
            r"接口 & 作用 & 验收要点\\",
            r"\midrule",
        ]
    )
    for a, b, c in api_rows:
        parts.append(f"{api_path_cell(a)} & {escape_latex(b)} & {escape_latex(c)}\\\\")
    parts.extend([r"\bottomrule", r"\end{longtable}"])
    test_rows = [
        ("单文档分析", "载入复杂PRD，关闭智能生成服务后运行", "健康度、评审队列、任务拆解、风险矩阵、决策依据均有结果"),
        ("智能生成服务生成链路", "开启智能生成服务，限制3到5条需求", "验收标准和测试用例能生成，且保留证据编号"),
        ("版本对比", "载入旧版/新版样例并开始对比", "显示新增、删除、修改需求，返工工时和风险影响不为空"),
        ("Kanban闭环", "切换需求卡片状态", "状态可前进/后退，刷新后通过localStorage尽量恢复"),
        ("澄清补全", "填写PM回答并生成补全需求", "补全结果不应只复述原文，应加入量化条件"),
        ("可编辑交付物", "修改PM修订稿并标记确认", "导出时优先采用PM确认版，保留系统初稿证据"),
        ("Markdown导出", "完成分析后点击导出", "包含需求分析、决策依据、PM分析、版本变更和澄清记录"),
    ]
    parts.extend(
        [
            r"\begin{longtable}{p{0.20\textwidth}p{0.36\textwidth}p{0.32\textwidth}}",
            r"\toprule",
            r"测试项 & 操作 & 通过标准\\",
            r"\midrule",
        ]
    )
    for a, b, c in test_rows:
        parts.append(f"{escape_latex(a)} & {escape_latex(b)} & {escape_latex(c)}\\\\")
    parts.extend([r"\bottomrule", r"\end{longtable}", r"\clearpage"])
    parts.append(appendix_section("附录D：人机协同评审记录样例"))
    parts.append(
        para(
            "为了体现项目不是简单生成文本，本系统保留系统初稿、PM修订稿、澄清回答、Kanban状态和版本变更影响。下面的记录样例可作为课程答辩时解释人机协同闭环的依据。"
        )
    )
    collaboration_rows = [
        ("系统发现问题", "需求出现“快速、稳定、友好”等模糊词", "系统将需求放入待澄清或待评审队列"),
        ("PM组织澄清", "PM向业务方追问P95响应时间、并发量、失败提示、日志记录", "问题不再停留在抽象描述"),
        ("系统补全需求", "根据PM回答生成补全后的需求文本", "补全稿包含可验证指标"),
        ("PM修订确认", "PM修改系统初稿并标记确认", "交付物由系统建议稿变为团队正式版本"),
        ("导出过程资产", "导出项目过程资产和排版报告", "保留智能化项目管理过程证据"),
    ]
    parts.extend(
        [
            r"\begin{longtable}{p{0.22\textwidth}p{0.38\textwidth}p{0.28\textwidth}}",
            r"\toprule",
            r"环节 & 记录内容 & 管理价值\\",
            r"\midrule",
        ]
    )
    for a, b, c in collaboration_rows:
        parts.append(f"{escape_latex(a)} & {escape_latex(b)} & {escape_latex(c)}\\\\")
    parts.extend([r"\bottomrule", r"\end{longtable}"])
    parts.append(
        para(
            "过程记录不再拆成大量重复附录，而是汇总为一张可复用模板。实际提交或答辩时，可根据小组真实会议、评审和验收情况补充日期、责任人和处理结论。"
        )
    )
    parts.extend(
        [
            r"\begin{longtable}{p{0.20\textwidth}p{0.30\textwidth}p{0.38\textwidth}}",
            r"\toprule",
            r"记录类型 & 建议记录内容 & 本项目对应证据\\",
            r"\midrule",
        ]
    )
    process_rows = [
        ("需求评审记录", "评审需求编号、问题类型、澄清结论和责任人", "范围页评审队列、澄清补全记录、PM确认稿"),
        ("计划调整记录", "调整原因、影响工作包、预计工时变化和里程碑影响", "WBS、甘特图、变更影响返工估算"),
        ("质量验收记录", "验收范围、阻塞项、复验动作、是否可提交", "质量验收中心截图、验收标准和接口验收清单"),
        ("风险处理记录", "风险来源、概率影响等级、应对措施和关闭证据", "风险矩阵、PM行动中心和历史案例依据"),
        ("变更控制记录", "旧版/新版差异、审批建议、受影响模块和测试范围", "版本对比页面、返工工时和受影响交付物"),
        ("提交检查记录", "报告页数、图片引用、目录结构、团队成员和PDF视觉检查", "最终PDF、图片引用检查和关键页渲染结果"),
    ]
    for a, b, c in process_rows:
        parts.append(f"{escape_latex(a)} & {escape_latex(b)} & {escape_latex(c)}\\\\")
    parts.extend([r"\bottomrule", r"\end{longtable}", r"\clearpage"])
    return "\n".join(parts) + "\n"


def build_tex() -> str:
    abstract = (
        r"\section*{摘要}" + "\n"
        r"\addcontentsline{toc}{section}{摘要}" + "\n"
        + para(
            "本报告围绕“基于证据增强与大语言模型的软件需求智能分析与项目经理驾驶舱”展开，系统阐述项目背景、范围定义、进度计划、成本估算、质量保证、干系人管理、沟通管理、风险管理、变更控制、实施监控和后期升级说明。项目以需求分析智能化为智能项目管理切入点，结合智能生成接口、组织过程资产库、规则审计和项目管理决策模型，实现从PRD到验收标准、测试用例、任务拆解、WBS、甘特图、风险矩阵和项目文档素材的完整流程自动化。"
        )
        + r"\clearpage" + "\n"
    )
    return preamble() + cover() + abstract + build_main_sections() + appendix() + r"\end{document}" + "\n"


def main() -> None:
    project_dir = Path(__file__).resolve().parents[1]
    root_dir = project_dir.parent
    report_dir = root_dir / REPORT_DIR_NAME
    report_dir.mkdir(exist_ok=True)
    copy_assets(project_dir, report_dir)
    tex_path = report_dir / TEX_NAME
    tex_path.write_text(build_tex(), encoding="utf-8")
    print(tex_path)


if __name__ == "__main__":
    main()
