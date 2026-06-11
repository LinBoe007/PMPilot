const STORAGE_KEY = "ra_rag_pm_workspace_v3";
const KANBAN_STATUSES = [
  { key: "review", label: "待评审" },
  { key: "clarify", label: "待澄清" },
  { key: "refined", label: "已补全" },
  { key: "generated", label: "已生成产物" },
  { key: "confirmed", label: "PM已确认" },
];

const VIEW_META = {
  overview: {
    badge: "项目控制",
    title: "PM 行动总览",
    subtitle: "聚合项目健康度、待办行动、范围风险、资源负载和交付状态。",
    hint: "总览只保留 PM 当前需要推动、拍板和跟踪的事项。",
  },
  review: {
    badge: "范围管理",
    title: "需求与范围评审",
    subtitle: "管理评审队列、范围边界、澄清问题和评审闭环。",
    hint: "先冻结范围边界和验收口径，再进入排期与派工。",
  },
  rag: {
    badge: "决策依据",
    title: "证据与历史案例",
    subtitle: "查看需求判断背后的文档片段、历史案例和相似返工记录。",
    hint: "这里用于证明建议不是凭空生成，适合评审会追溯依据。",
  },
  planning: {
    badge: "计划控制",
    title: "计划、风险与里程碑",
    subtitle: "跟踪 WBS、里程碑、风险矩阵、成本预警和沟通计划。",
    hint: "PM 重点看偏差、依赖、缓冲和需要升级的风险。",
  },
  team: {
    badge: "资源管理",
    title: "团队资源与派工",
    subtitle: "结合成员技能、历史绩效和当前负载生成可编辑派工建议。",
    hint: "正式派工以 PM 确认版为准，系统只提供候选和理由。",
  },
  quality: {
    badge: "质量保证",
    title: "质量验收",
    subtitle: "统一管理验收准备、质量结论、阻塞项和发布前风险判断。",
    hint: "PM 重点看是否具备验收条件、哪些问题阻塞提交、下一步由谁推动。",
  },
  changes: {
    badge: "变更控制",
    title: "变更审批",
    subtitle: "评估需求变更影响、返工工时、受影响角色和回归范围。",
    hint: "高影响变更进入 CCB 审批，审批后再调整基线。",
  },
  deliverables: {
    badge: "交付确认",
    title: "交付确认中心",
    subtitle: "编辑并确认验收标准、任务拆解、风险建议和报告素材。",
    hint: "导出时优先采用 PM 修订版，系统初稿只作为协同记录。",
  },
};

const DEFAULT_PROJECT_KEYWORD = "智考云";
const DEFAULT_ANALYSIS_REQUIREMENT_LIMIT = 40;
const DEFAULT_USE_LLM = false;
const DEFAULT_ANALYSIS_USE_LLM = false;

const state = {
  result: null,
  compareResult: null,
  projects: [],
  currentProjectId: null,
  selectedReqId: null,
  activeView: "overview",
  activeTab: "gwt",
  artifactTab: "gwt",
  mode: "single",
  markdownReport: "",
  kanban: {},
  pmEdits: {},
  refined: {},
  reqevaluations: {},
  reqevalLoading: false,
  assignmentOverrides: {},
  qualityPreflight: null,
  qualityRuns: [],
  selectedQualityRun: null,
  qualityLoading: false,
  inputDrawerOpen: true,
  qualityTab: "report",
  knowledgeCases: [],
};

const els = {
  prdInput: document.querySelector("#prdInput"),
  fileInput: document.querySelector("#fileInput"),
  loadSampleBtn: document.querySelector("#loadSampleBtn"),
  analyzeBtn: document.querySelector("#analyzeBtn"),
  downloadMdBtn: document.querySelector("#downloadMdBtn"),
  healthRing: document.querySelector("#healthRing"),
  nextAction: document.querySelector("#nextAction"),
  reviewQueue: document.querySelector("#reviewQueue"),
  requirementList: document.querySelector("#requirementList"),
  taskCount: document.querySelector("#taskCount"),
  wbsCount: document.querySelector("#wbsCount"),
  ganttWeeks: document.querySelector("#ganttWeeks"),
  wbsPanel: document.querySelector("#wbsPanel"),
  ganttPanel: document.querySelector("#ganttPanel"),
  changeImpactPanel: document.querySelector("#changeImpactPanel"),
  stakeholderPanel: document.querySelector("#stakeholderPanel"),
  docSectionsPanel: document.querySelector("#docSectionsPanel"),
  controlTowerPanel: document.querySelector("#controlTowerPanel"),
  roleLoad: document.querySelector("#roleLoad"),
  taskBoard: document.querySelector("#taskBoard"),
  riskMatrix: document.querySelector("#riskMatrix"),
  questionList: document.querySelector("#questionList"),
  scopeList: document.querySelector("#scopeList"),
  ragGraph: document.querySelector("#ragGraph"),
  auditCompare: document.querySelector("#auditCompare"),
  outputPanel: document.querySelector("#outputPanel"),
  toast: document.querySelector("#toast"),
  main: document.querySelector(".main"),
  inputDrawer: document.querySelector("#inputDrawer"),
  drawerScrim: document.querySelector("#drawerScrim"),
  inputDrawerToggle: document.querySelector("#inputDrawerToggle"),
  inputDrawerClose: document.querySelector("#inputDrawerClose"),
  projectCommandMount: document.querySelector("#projectCommandMount"),
  sideNavMount: document.querySelector("#sideNavMount"),
  pageBadge: document.querySelector("#pageBadge"),
  pageTitle: document.querySelector("#pageTitle"),
  pageSubtitle: document.querySelector("#pageSubtitle"),
  pageHint: document.querySelector("#pageHint"),
  metrics: {
    health: document.querySelector("#mHealth"),
    healthLabel: document.querySelector("#mHealthLabel"),
    review: document.querySelector("#mReview"),
    highRisk: document.querySelector("#mHighRisk"),
    scope: document.querySelector("#mScope"),
    hours: document.querySelector("#mHours"),
    coverage: document.querySelector("#mCoverage"),
    evidence: document.querySelector("#mEvidence"),
  },
};

init();

function init() {
  loadWorkspace();
  injectCollaborationUi();
  configureViewPanels();
  loadProjects();
  loadKnowledgeCases();
  loadQualityPreflight();
  renderQualityCenter();
  bindEvents();
  syncModeUi();
  applyInputDrawer();
  applyActiveView();
  applyQualityTab();
  renderCollaboration();
}

function injectCollaborationUi() {
  els.projectCommandMount.insertAdjacentHTML("beforeend", `
    <section class="project-card command-project-card">
      <div id="projectPicker" class="project-picker">
        <button id="projectPickerButton" class="project-picker-button" type="button" aria-haspopup="listbox" aria-expanded="false">
          <span class="project-picker-main">
            <span id="projectPickerName">选择项目</span>
            <small id="projectPickerDesc">本地项目档案</small>
          </span>
          <span id="projectPickerStatus" class="project-picker-status">待选择</span>
          <span class="project-picker-arrow" aria-hidden="true"></span>
        </button>
        <div id="projectPickerMenu" class="project-picker-menu" role="listbox"></div>
      </div>
      <select id="projectSelect" class="project-select"></select>
      <div class="control-row">
        <button id="createProjectBtn" class="secondary-light-btn" type="button">新建</button>
        <button id="initMockDataBtn" class="secondary-light-btn" type="button">初始化</button>
      </div>
    </section>
  `);

  els.sideNavMount.insertAdjacentHTML("beforeend", `
    <nav class="view-tabs" aria-label="工作台导航">
      <button class="view-tab active" data-view-tab="overview" type="button"><span>总览</span><small>行动中心</small></button>
      <button class="view-tab" data-view-tab="review" type="button"><span>范围</span><small>需求评审</small></button>
      <button class="view-tab" data-view-tab="planning" type="button"><span>计划</span><small>风险里程碑</small></button>
      <button class="view-tab" data-view-tab="team" type="button"><span>资源</span><small>团队派工</small></button>
      <button class="view-tab" data-view-tab="quality" type="button"><span>质量</span><small>验收准备</small></button>
      <button class="view-tab" data-view-tab="changes" type="button"><span>变更</span><small>审批影响</small></button>
      <button class="view-tab" data-view-tab="rag" type="button"><span>依据</span><small>历史证据</small></button>
      <button class="view-tab" data-view-tab="deliverables" type="button"><span>交付</span><small>确认导出</small></button>
    </nav>
  `);

  const metrics = document.querySelector(".metrics");
  metrics.insertAdjacentHTML("afterend", `
    <section class="panel pm-action-panel">
      <div class="panel-head">
        <div>
          <h2>PM 行动中心</h2>
          <p>把需求评审、范围冻结、资源确认和质量验收转成可执行的管理动作。</p>
        </div>
      </div>
      <div id="pmActionCenter" class="pm-action-center empty-state">
        <p>载入项目并开始分析后，这里会生成 PM 本周需要推动的行动清单。</p>
      </div>
    </section>

    <section class="panel project-overview-panel">
      <div class="panel-head">
        <div>
          <h2>项目档案</h2>
          <p>当前下拉框保存的是本地项目档案；切换项目会恢复对应的需求、分析快照、变更结果和 PM 确认内容。</p>
        </div>
      </div>
      <div id="projectOverview" class="project-overview empty-state">
        <p>初始化模拟数据或新建项目后展示项目档案。</p>
      </div>
    </section>

    <section class="panel change-management-panel">
      <div class="panel-head">
        <div>
          <h2>变更管理中心</h2>
          <p>版本对比作为项目管理能力保留，但不再作为独立工作模式；在这里处理变更请求、影响评分和回归范围。</p>
        </div>
      </div>
      <div class="compare-workbench">
        <section class="compare-input-card">
          <div class="block-title">
            <h3>旧版 PRD</h3>
            <span>变更前</span>
          </div>
          <textarea id="oldPrdInput" class="compare-textarea" spellcheck="false" placeholder="粘贴旧版 PRD，或使用样例生成"></textarea>
        </section>
        <section class="compare-input-card">
          <div class="block-title">
            <h3>新版 PRD</h3>
            <span>变更后</span>
          </div>
          <textarea id="newPrdInput" class="compare-textarea" spellcheck="false" placeholder="粘贴新版 PRD，系统会识别新增、删除、修改需求"></textarea>
        </section>
      </div>
      <div class="compare-toolbar">
        <button id="loadCompareSampleBtn" class="secondary-light-btn" type="button">载入变更样例</button>
        <button id="compareBtn" class="primary-light-btn" type="button">开始变更影响分析</button>
        <span id="compareSummary">等待对比</span>
      </div>
      <div id="versionComparePanel" class="version-compare empty-state">
        <p>输入旧版和新版 PRD 后，系统会识别新增、删除、修改需求，并输出返工工时、审批建议、受影响角色和相似历史变更。</p>
      </div>
    </section>

    <section class="panel collab-panel">
      <div class="panel-head">
        <div>
          <h2>评审闭环与澄清补全</h2>
          <p>把评审状态、澄清问题、业务方回答和 PM 确认稿串成闭环。</p>
        </div>
      </div>
      <div class="collab-grid">
        <section class="collab-block wide">
          <div class="block-title">
            <h3>评审闭环 Kanban</h3>
            <span id="kanbanSummary">0 条需求</span>
          </div>
          <div id="kanbanBoard" class="kanban-board empty-state">
            <p>分析完成后，需求会进入评审闭环看板。</p>
          </div>
        </section>
        <section class="collab-block">
          <div class="block-title">
            <h3>澄清问题 → 需求补全</h3>
            <span id="refineStatus">PM 回答后生成</span>
          </div>
          <div id="refinePanel" class="refine-panel empty-state">
            <p>选择需求后，在澄清问题中填写业务方回答，系统会生成补全后的需求。</p>
          </div>
        </section>
      </div>
    </section>

    <section class="panel reqeval-panel">
      <div class="panel-head">
        <div>
          <h2>需求质量评估</h2>
          <p>对当前选中需求输出质量分、主要问题、澄清问题、验收标准初稿和改写建议。</p>
        </div>
        <div class="reqeval-actions">
          <span id="reqevalModeBadge" class="reqeval-mode-badge">评审助手就绪</span>
          <button id="reqevalBtn" class="primary-light-btn" type="button">评估当前需求</button>
        </div>
      </div>
      <div class="reqeval-brief">
        <article>
          <span>当前能力</span>
          <b>需求质量评审</b>
          <p>选择需求后即可检查模糊表述、缺失信息和验收边界。</p>
        </article>
        <article>
          <span>组织规范</span>
          <b>可持续沉淀</b>
          <p>后续可接入团队历史评审标准，让判断口径更贴合组织经验。</p>
        </article>
        <article>
          <span>输出结构</span>
          <b>5 类决策信息</b>
          <p>问题、缺失信息、澄清问题、验收标准和改写建议。</p>
        </article>
      </div>
      <div id="reqevalPanel" class="reqeval-result empty-state">
        <p>选择一条需求后点击评估，系统会生成 PM 可直接复核的质量结论。</p>
      </div>
    </section>

    <section class="panel editable-panel">
      <div class="panel-head">
        <div>
          <h2>PM 可编辑交付物中心</h2>
          <p>左侧为系统初稿，右侧为 PM 修订版；导出时优先使用 PM 确认内容。</p>
        </div>
        <div class="artifact-actions">
          <button id="adoptAiBtn" class="tab-btn" type="button">采纳初稿</button>
          <button id="saveEditBtn" class="tab-btn" type="button">保存修订</button>
          <button id="confirmEditBtn" class="tab-btn primary-tab" type="button">标记确认</button>
        </div>
      </div>
      <div id="editableCenter" class="editable-center empty-state">
        <p>分析完成并选择需求后，可编辑验收标准、测试用例、任务拆解、风险建议和补全需求。</p>
      </div>
    </section>
  `);

  document.querySelector(".plan-panel").insertAdjacentHTML("afterend", `
    <section class="panel knowledge-panel">
      <div class="panel-head">
        <div>
          <h2>组织过程资产</h2>
          <p>沉淀相似需求、变更、质量问题和风险经验，为 PM 评审提供可引用依据。</p>
        </div>
      </div>
      <div id="historyEvidencePanel" class="history-evidence empty-state">
        <p>分析后展示与当前需求相似的历史案例。</p>
      </div>
    </section>

    <section class="panel assignment-panel">
      <div class="panel-head">
        <div>
          <h2>团队能力画像与智能派工</h2>
          <p>结合成员技能、历史绩效和当前负载推荐负责人；PM 可修改并确认正式派工。</p>
        </div>
      </div>
      <div id="teamProfilePanel" class="team-profile empty-state">
        <p>初始化模拟数据后展示团队成员画像。</p>
      </div>
      <div id="assignmentPanel" class="assignment-board empty-state">
        <p>分析后根据任务拆解生成负责人推荐。</p>
      </div>
    </section>

    <section class="panel quality-panel">
      <div class="panel-head">
        <div>
          <h2>质量验收中心</h2>
          <p>统一管理验收准备、环境阻塞、测试执行、质量记录和发布前风险判断。</p>
        </div>
        <div class="quality-actions">
          <button id="importJavaeeCaseBtn" class="secondary-light-btn" type="button">导入智考云案例</button>
          <button id="qualityPreflightBtn" class="secondary-light-btn" type="button">重新预检</button>
        </div>
      </div>
      <div class="quality-kpis">
        <article>
          <span>当前案例项目</span>
          <b id="qualityProjectName">-</b>
          <p>可从项目下拉框切换历史项目。</p>
        </article>
        <article>
          <span>环境状态</span>
          <b id="qualityEnvStatus">未预检</b>
          <p id="qualityEnvSummary">等待环境检查。</p>
        </article>
        <article>
          <span>最近测试结果</span>
          <b id="qualityLastStatus">-</b>
          <p id="qualityLastMeta">暂无验收记录。</p>
        </article>
      </div>
      <section id="qualityDecisionPanel" class="quality-decision-panel empty-state">
        <p>完成预检或验收后，这里会汇总是否具备提交条件、主要阻塞项和下一步动作。</p>
      </section>
      <div class="quality-layout">
        <section class="quality-block">
          <div class="block-title">
            <h3>验收准备检查</h3>
            <span id="qualityPreflightSummary">未检查</span>
          </div>
          <div id="qualityPreflightPanel" class="quality-checks empty-state">
            <p>点击重新预检，检查验收所需服务、案例数据和截图留痕条件。</p>
          </div>
        </section>
        <section class="quality-block">
          <div class="block-title">
            <h3>发起验收检查</h3>
            <span>留痕记录</span>
          </div>
          <div class="quality-runner">
            <label>
              <span>验收类型</span>
              <select id="qualityTestType" class="project-select">
                <option value="e2e-login">登录验收流程</option>
                <option value="ai-generated">自定义验收场景</option>
                <option value="junit-unit">模块检查</option>
                <option value="api-test">接口验收</option>
                <option value="workflow">业务流程验收</option>
              </select>
            </label>
            <label>
              <span>验收场景 / 关注点</span>
              <textarea id="qualityScenario" class="quality-scenario" spellcheck="false" placeholder="例如：管理员登录后查看考试统计，并确认无权限访问会被拦截。"></textarea>
            </label>
            <button id="qualityRunBtn" class="primary-light-btn" type="button">生成验收记录</button>
          </div>
        </section>
      </div>
      <div class="quality-details">
        <div class="quality-detail-tabs" aria-label="测试结果详情">
          <button class="quality-detail-tab active" data-quality-tab="report" type="button">验收结论</button>
          <button class="quality-detail-tab" data-quality-tab="screenshot" type="button">截图留痕</button>
          <button class="quality-detail-tab" data-quality-tab="history" type="button">历史记录</button>
          <button class="quality-detail-tab" data-quality-tab="log" type="button">过程记录</button>
          <button class="quality-detail-tab" data-quality-tab="code" type="button">复用资料</button>
        </div>
        <div class="quality-detail-body">
          <section class="quality-block quality-detail-pane active" data-quality-pane="report">
            <div class="block-title">
              <h3>验收结论</h3>
              <span>质量建议</span>
            </div>
            <div id="qualityReportPanel" class="quality-report empty-state">
              <p>执行后生成面向 PM 的验收结论。</p>
            </div>
          </section>
          <section class="quality-block quality-detail-pane" data-quality-pane="log">
            <div class="block-title">
              <h3>过程记录</h3>
              <span id="qualityRunStatus">等待执行</span>
            </div>
            <pre id="qualityLogPanel" class="quality-log empty-state">暂无过程记录。</pre>
          </section>
          <section class="quality-block quality-detail-pane" data-quality-pane="screenshot">
            <div class="block-title">
              <h3>截图留痕</h3>
              <span>验收证据</span>
            </div>
            <div id="qualityScreenshotPanel" class="quality-screenshot empty-state">
              <p>验收结束后显示截图。</p>
            </div>
          </section>
          <section class="quality-block quality-detail-pane" data-quality-pane="code">
            <div class="block-title">
              <h3>复用资料</h3>
              <span>可归档复用</span>
            </div>
            <pre id="qualityCodePanel" class="quality-code empty-state">暂无可复用资料。</pre>
          </section>
          <section class="quality-block quality-detail-pane" data-quality-pane="history">
            <div class="block-title">
              <h3>历史测试记录</h3>
              <span>当前项目</span>
            </div>
            <div id="qualityRunsPanel" class="quality-runs empty-state">
              <p>当前项目暂无测试记录。</p>
            </div>
          </section>
        </div>
      </div>
    </section>
  `);

  Object.assign(els, {
    projectPicker: document.querySelector("#projectPicker"),
    projectPickerButton: document.querySelector("#projectPickerButton"),
    projectPickerName: document.querySelector("#projectPickerName"),
    projectPickerDesc: document.querySelector("#projectPickerDesc"),
    projectPickerStatus: document.querySelector("#projectPickerStatus"),
    projectPickerMenu: document.querySelector("#projectPickerMenu"),
    projectSelect: document.querySelector("#projectSelect"),
    pmActionCenter: document.querySelector("#pmActionCenter"),
    projectOverview: document.querySelector("#projectOverview"),
    createProjectBtn: document.querySelector("#createProjectBtn"),
    initMockDataBtn: document.querySelector("#initMockDataBtn"),
    viewTabs: document.querySelectorAll(".view-tab"),
    modeBtns: document.querySelectorAll(".mode-btn"),
    compareControls: document.querySelector("#compareControls"),
    oldPrdInput: document.querySelector("#oldPrdInput"),
    newPrdInput: document.querySelector("#newPrdInput"),
    loadCompareSampleBtn: document.querySelector("#loadCompareSampleBtn"),
    compareBtn: document.querySelector("#compareBtn"),
    compareSummary: document.querySelector("#compareSummary"),
    versionComparePanel: document.querySelector("#versionComparePanel"),
    kanbanSummary: document.querySelector("#kanbanSummary"),
    kanbanBoard: document.querySelector("#kanbanBoard"),
    refineStatus: document.querySelector("#refineStatus"),
    refinePanel: document.querySelector("#refinePanel"),
    reqevalModeBadge: document.querySelector("#reqevalModeBadge"),
    reqevalBtn: document.querySelector("#reqevalBtn"),
    reqevalPanel: document.querySelector("#reqevalPanel"),
    editableCenter: document.querySelector("#editableCenter"),
    adoptAiBtn: document.querySelector("#adoptAiBtn"),
    saveEditBtn: document.querySelector("#saveEditBtn"),
    confirmEditBtn: document.querySelector("#confirmEditBtn"),
    historyEvidencePanel: document.querySelector("#historyEvidencePanel"),
    teamProfilePanel: document.querySelector("#teamProfilePanel"),
    assignmentPanel: document.querySelector("#assignmentPanel"),
    importJavaeeCaseBtn: document.querySelector("#importJavaeeCaseBtn"),
    qualityPreflightBtn: document.querySelector("#qualityPreflightBtn"),
    qualityProjectName: document.querySelector("#qualityProjectName"),
    qualityEnvStatus: document.querySelector("#qualityEnvStatus"),
    qualityEnvSummary: document.querySelector("#qualityEnvSummary"),
    qualityLastStatus: document.querySelector("#qualityLastStatus"),
    qualityLastMeta: document.querySelector("#qualityLastMeta"),
    qualityPreflightSummary: document.querySelector("#qualityPreflightSummary"),
    qualityDecisionPanel: document.querySelector("#qualityDecisionPanel"),
    qualityPreflightPanel: document.querySelector("#qualityPreflightPanel"),
    qualityTestType: document.querySelector("#qualityTestType"),
    qualityScenario: document.querySelector("#qualityScenario"),
    qualityRunBtn: document.querySelector("#qualityRunBtn"),
    qualityRunStatus: document.querySelector("#qualityRunStatus"),
    qualityLogPanel: document.querySelector("#qualityLogPanel"),
    qualityScreenshotPanel: document.querySelector("#qualityScreenshotPanel"),
    qualityCodePanel: document.querySelector("#qualityCodePanel"),
    qualityReportPanel: document.querySelector("#qualityReportPanel"),
    qualityRunsPanel: document.querySelector("#qualityRunsPanel"),
  });
}

function configureViewPanels() {
  const viewMap = [
    [".metrics", "overview"],
    [".pm-action-panel", "overview"],
    [".project-overview-panel", "overview"],
    [".queue-panel", "review"],
    [".collab-panel", "review"],
    [".reqeval-panel", "review"],
    [".evidence-panel", "rag"],
    [".knowledge-panel", "rag"],
    [".plan-panel", "planning"],
    [".decision-panel", "planning"],
    [".assignment-panel", "team"],
    [".quality-panel", "quality"],
    [".change-management-panel", "changes"],
    [".editable-panel", "deliverables"],
    [".output-panel-wrap", "deliverables"],
  ];
  viewMap.forEach(([selector, view]) => {
    document.querySelectorAll(selector).forEach((node) => {
      node.dataset.view = view;
    });
  });
}

function applyActiveView() {
  const active = state.activeView || "overview";
  els.viewTabs?.forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.viewTab === active);
  });
  document.querySelectorAll("[data-view]").forEach((node) => {
    node.classList.toggle("view-hidden", node.dataset.view !== active);
  });
  renderPageChrome();
}

function bindEvents() {
  els.loadSampleBtn.addEventListener("click", loadSample);
  els.analyzeBtn.addEventListener("click", analyze);
  els.inputDrawerToggle?.addEventListener("click", () => setInputDrawerOpen(!state.inputDrawerOpen));
  els.inputDrawerClose?.addEventListener("click", () => setInputDrawerOpen(false));
  els.drawerScrim?.addEventListener("click", () => setInputDrawerOpen(false));
  els.fileInput.addEventListener("change", handleFile);
  els.downloadMdBtn.addEventListener("click", downloadMarkdown);
  els.projectSelect.addEventListener("change", () => switchProject(Number(els.projectSelect.value)));
  els.projectPickerButton?.addEventListener("click", () => setProjectPickerOpen(!els.projectPicker?.classList.contains("open")));
  els.projectPickerMenu?.addEventListener("click", (event) => {
    const option = event.target.closest("[data-project-id]");
    if (!option) return;
    const projectId = Number(option.dataset.projectId);
    if (!projectId) return;
    setProjectPickerOpen(false);
    if (Number(projectId) !== Number(state.currentProjectId)) {
      els.projectSelect.value = String(projectId);
      switchProject(projectId);
    }
  });
  document.addEventListener("click", (event) => {
    if (!els.projectPicker?.contains(event.target)) {
      setProjectPickerOpen(false);
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") setProjectPickerOpen(false);
  });
  els.createProjectBtn.addEventListener("click", createProject);
  els.initMockDataBtn.addEventListener("click", resetMockData);
  els.loadCompareSampleBtn.addEventListener("click", loadCompareSample);
  els.compareBtn.addEventListener("click", compareVersions);
  els.adoptAiBtn.addEventListener("click", adoptAiDraft);
  els.saveEditBtn.addEventListener("click", saveCurrentEdit);
  els.confirmEditBtn.addEventListener("click", confirmCurrentEdit);
  els.reqevalBtn.addEventListener("click", evaluateSelectedRequirement);
  els.importJavaeeCaseBtn.addEventListener("click", importJavaeeCase);
  els.qualityPreflightBtn.addEventListener("click", loadQualityPreflight);
  els.qualityRunBtn.addEventListener("click", runQualityTest);
  document.querySelectorAll("[data-quality-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.qualityTab = btn.dataset.qualityTab || "report";
      applyQualityTab();
      saveWorkspace();
    });
  });

  els.viewTabs.forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeView = btn.dataset.viewTab || "overview";
      applyActiveView();
      saveWorkspace();
    });
  });

  els.modeBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      state.mode = btn.dataset.mode;
      syncModeUi();
      saveWorkspace();
    });
  });

  document.querySelectorAll(".tab-btn[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeTab = btn.dataset.tab;
      state.artifactTab = btn.dataset.tab;
      document.querySelectorAll(".tab-btn[data-tab]").forEach((item) => item.classList.remove("active"));
      btn.classList.add("active");
      renderOutput();
      renderEditableCenter();
      saveWorkspace();
    });
  });
}

function renderPageChrome() {
  const active = state.activeView || "overview";
  const meta = VIEW_META[active] || VIEW_META.overview;
  if (els.pageBadge) els.pageBadge.textContent = meta.badge;
  if (els.pageTitle) els.pageTitle.textContent = meta.title;
  if (els.pageSubtitle) els.pageSubtitle.textContent = meta.subtitle;
  if (els.pageHint) {
    const caseCount = state.knowledgeCases?.length || 0;
    els.pageHint.textContent = active === "overview" && caseCount
      ? `本地历史知识库已加载 ${caseCount} 条案例，可辅助变更评估、风险判断和人员派工。`
      : meta.hint;
  }
}

function setInputDrawerOpen(open) {
  state.inputDrawerOpen = Boolean(open);
  applyInputDrawer();
  saveWorkspace();
}

function applyInputDrawer() {
  const open = Boolean(state.inputDrawerOpen);
  document.body.classList.toggle("drawer-open", open);
  els.inputDrawer?.classList.toggle("collapsed", !open);
  els.drawerScrim?.classList.toggle("active", open);
  if (els.inputDrawerToggle) {
    els.inputDrawerToggle.textContent = open ? "收起输入" : "需求输入";
  }
}

function applyQualityTab() {
  const active = state.qualityTab || "report";
  document.querySelectorAll("[data-quality-tab]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.qualityTab === active);
  });
  document.querySelectorAll("[data-quality-pane]").forEach((pane) => {
    pane.classList.toggle("active", pane.dataset.qualityPane === active);
  });
}

async function loadProjects() {
  try {
    const res = await fetch("/api/projects");
    const data = await res.json();
    state.projects = data.projects || [];
    const fallback = preferredProjectId(data.current_project?.project_id);
    state.currentProjectId = fallback;
    state.result = null;
    if (fallback) {
      localStorage.setItem(`${STORAGE_KEY}_project_id`, String(fallback));
    }
    renderProjectSelect();
    const hydrated = hydrateProjectDetail(data.current_project, { hydrate: true });
    if (!hydrated) {
      await loadProjectDetail(state.currentProjectId, { hydrate: true });
    }
    await loadQualityRuns();
  } catch (error) {
    toast("项目工作区加载失败");
  }
}

function preferredProjectId(fallbackId = null) {
  const preferred = state.projects.find((project) => String(project.name || "").includes(DEFAULT_PROJECT_KEYWORD));
  return preferred?.project_id || fallbackId || state.projects[0]?.project_id || null;
}

async function loadKnowledgeCases() {
  try {
    const res = await fetch("/api/knowledge-cases");
    const data = await res.json();
    state.knowledgeCases = data.cases || [];
  } catch {
    state.knowledgeCases = [];
  }
  renderMetrics();
  renderPmActionCenter();
  renderProjectOverview();
  renderHistoryEvidence();
  renderPageChrome();
}

function renderProjectSelect() {
  if (!els.projectSelect) return;
  els.projectSelect.innerHTML = state.projects.map((project) => `
    <option value="${escapeHtml(project.project_id)}" ${Number(project.project_id) === Number(state.currentProjectId) ? "selected" : ""}>
      ${escapeHtml(project.name)}${project.last_analyzed_at ? " · 已分析" : ""}
    </option>
  `).join("");
  if (state.currentProjectId) {
    els.projectSelect.value = String(state.currentProjectId);
  }
  renderProjectPicker();
  renderPmActionCenter();
  renderProjectOverview();
}

function currentProject() {
  return state.projects.find((project) => Number(project.project_id) === Number(state.currentProjectId)) || null;
}

function projectInitials(name = "") {
  const compact = String(name).replace(/\s+/g, "");
  return compact.slice(0, 2) || "PM";
}

function projectStatusLabel(project) {
  if (!project) return "待选择";
  return project.last_analyzed_at ? "已分析" : "待分析";
}

function setProjectPickerOpen(open) {
  if (!els.projectPicker || !els.projectPickerButton) return;
  els.projectPicker.classList.toggle("open", Boolean(open));
  els.projectPickerButton.setAttribute("aria-expanded", String(Boolean(open)));
}

function renderProjectPicker() {
  if (!els.projectPicker || !els.projectPickerButton || !els.projectPickerMenu) return;
  const project = currentProject();
  const description = project?.description || "本地项目档案";
  els.projectPickerName.textContent = project?.name || "选择项目";
  els.projectPickerDesc.textContent = description.length > 34 ? `${description.slice(0, 34)}...` : description;
  els.projectPickerStatus.textContent = projectStatusLabel(project);
  els.projectPickerStatus.classList.toggle("analyzed", Boolean(project?.last_analyzed_at));
  els.projectPickerMenu.innerHTML = (state.projects || []).map((item) => {
    const active = Number(item.project_id) === Number(state.currentProjectId);
    const status = projectStatusLabel(item);
    const desc = item.description || "暂无项目说明";
    const meta = item.last_analyzed_at ? `最近分析：${item.last_analyzed_at}` : desc;
    return `
      <button class="project-picker-option ${active ? "active" : ""}" data-project-id="${escapeHtml(item.project_id)}" role="option" aria-selected="${active}" type="button">
        <span class="project-option-mark">${escapeHtml(projectInitials(item.name))}</span>
        <span class="project-option-copy">
          <b>${escapeHtml(item.name)}</b>
          <small>${escapeHtml(meta)}</small>
        </span>
        <span class="project-option-badge ${item.last_analyzed_at ? "analyzed" : ""}">${escapeHtml(status)}</span>
      </button>
    `;
  }).join("") || `
    <div class="project-picker-empty">
      <b>暂无项目</b>
      <span>初始化数据后会生成默认演示项目。</span>
    </div>
  `;
}

function knowledgeTypeStats() {
  const cases = state.knowledgeCases || [];
  return cases.reduce((acc, item) => {
    const type = item.case_type || "历史案例";
    acc[type] = (acc[type] || 0) + 1;
    return acc;
  }, {});
}

function renderPmActionCenter() {
  if (!els.pmActionCenter) return;
  const project = currentProject();
  const dashboard = state.result?.pm_dashboard || {};
  const controlTower = state.result?.control_tower || {};
  const reviewQueue = state.result?.review_queue || [];
  const scopeItems = state.result?.scope_control || [];
  const questions = state.result?.clarification_questions || [];
  const assignments = state.result?.assignment_recommendations?.recommendations || [];
  const confirmedAssignments = Object.values(state.assignmentOverrides || {})
    .filter((item) => item?.status === "confirmed").length;
  const unconfirmedAssignments = Math.max(0, assignments.length - confirmedAssignments);

  if (!project || !state.result) {
    els.pmActionCenter.classList.add("empty-state");
    els.pmActionCenter.innerHTML = `
      <div class="pm-empty-brief">
        <b>还没有形成项目行动清单</b>
        <span>载入 PRD 并开始分析后，系统会把需求、风险、资源和质量结果转成 PM 可执行动作。</span>
      </div>
    `;
    return;
  }

  const priorityItems = reviewQueue.slice(0, 4).map((item) => ({
    label: item.priority || "P2",
    title: `${item.req_id} · ${item.issue_type || "需求评审"}`,
    detail: item.reason || item.suggested_action || "需要补齐验收口径。",
    owner: item.owner_role || "产品经理",
    tone: item.priority === "P0" || item.risk_level === "高" ? "danger" : "warning",
  }));
  const decisionItems = [
    controlTower.status ? {
      label: controlTower.status,
      title: "是否冻结范围并召开评审会",
      detail: controlTower.recommendation || dashboard.next_action || "需要 PM 判断是否调整基线。",
      owner: "项目经理",
      tone: String(controlTower.status).includes("红") ? "danger" : "warning",
    } : null,
    scopeItems.length ? {
      label: `${scopeItems.length} 项`,
      title: "范围边界需要量化",
      detail: scopeItems[0]?.proposed_quantification || "把模糊描述改成可验收指标。",
      owner: "产品经理",
      tone: "warning",
    } : null,
    unconfirmedAssignments ? {
      label: `${unconfirmedAssignments} 项`,
      title: "派工建议待 PM 确认",
      detail: "确认负责人、工时和优先级后再进入迭代计划。",
      owner: "项目经理",
      tone: "info",
    } : null,
  ].filter(Boolean);
  const deliveryItems = [
    {
      label: `${dashboard.coverage_rate ?? 0}%`,
      title: "验收追溯覆盖率",
      detail: (dashboard.coverage_rate ?? 0) >= 90 ? "覆盖率已达到演示验收标准，继续关注关键场景质量。" : "需要补齐验收标准和测试用例。",
      owner: "测试负责人",
      tone: (dashboard.coverage_rate ?? 0) >= 90 ? "success" : "warning",
    },
    {
      label: `${dashboard.estimated_hours || 0}h`,
      title: "当前工作量基线",
      detail: `P80 估算 ${controlTower.p80_hours || "-"}h，预算超支概率 ${controlTower.overrun_probability ?? "-"}%。`,
      owner: "项目经理",
      tone: (controlTower.overrun_probability || 0) > 50 ? "danger" : "info",
    },
    questions[0] ? {
      label: questions[0].priority || "中",
      title: "下次评审会必须追问",
      detail: questions[0].question,
      owner: questions[0].participants || "产品经理、业务方、测试",
      tone: "warning",
    } : null,
  ].filter(Boolean);

  els.pmActionCenter.classList.remove("empty-state");
  els.pmActionCenter.innerHTML = `
    <div class="pm-action-layout">
      ${pmActionColumn("本周优先推动", priorityItems, "暂无高优先级评审项。")}
      ${pmActionColumn("需要 PM 拍板", decisionItems, "暂无需要升级的决策。")}
      ${pmActionColumn("验收与交付关注", deliveryItems, "暂无交付阻塞项。")}
    </div>
  `;
}

function pmActionColumn(title, items, emptyText) {
  return `
    <section class="pm-action-column">
      <div class="pm-action-column-head">
        <h3>${escapeHtml(title)}</h3>
        <span>${escapeHtml(String(items.length))}</span>
      </div>
      <div class="pm-action-list">
        ${items.length ? items.map(pmActionItem).join("") : `<p>${escapeHtml(emptyText)}</p>`}
      </div>
    </section>
  `;
}

function pmActionItem(item) {
  return `
    <article class="pm-action-item ${escapeHtml(item.tone || "info")}">
      <div>
        <span>${escapeHtml(item.label || "待办")}</span>
        <b>${escapeHtml(item.title || "")}</b>
      </div>
      <p>${escapeHtml(item.detail || "")}</p>
      <small>${escapeHtml(item.owner || "项目经理")}</small>
    </article>
  `;
}

function renderProjectOverview() {
  if (!els.projectOverview) return;
  const project = currentProject();
  if (!project) {
    els.projectOverview.classList.add("empty-state");
    els.projectOverview.innerHTML = `
      <div class="pm-empty-brief">
        <b>暂无项目档案</b>
        <span>点击“初始化”生成智考云案例项目，或点击“新建”创建新的本地项目。</span>
      </div>
    `;
    return;
  }
  const total = state.projects.length;
  const analyzed = state.projects.filter((item) => item.last_analyzed_at).length;
  const reqCount = state.result?.requirements?.length || 0;
  const restoringSnapshot = Boolean(project?.last_analyzed_at && !state.result);
  const analysisLabel = restoringSnapshot ? "恢复中" : `${reqCount} 条需求`;
  const analysisHint = restoringSnapshot
    ? "正在恢复该项目的分析快照"
    : project.last_analyzed_at
      ? `最近分析：${project.last_analyzed_at}`
      : "当前项目还没有分析快照";
  const compareSummary = state.compareResult?.version_compare?.summary || {};
  const cases = state.knowledgeCases || [];
  const typeStats = knowledgeTypeStats();
  const topTypes = Object.entries(typeStats)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5);
  const recentCases = cases.slice(0, 3);
  els.projectOverview.classList.remove("empty-state");
  els.projectOverview.innerHTML = `
    <div class="project-overview-grid">
      <article>
        <span>当前项目</span>
        <b>${escapeHtml(project.name)}</b>
        <p>${escapeHtml(project.description || "暂无项目说明")}</p>
      </article>
      <article>
        <span>项目库</span>
        <b>${escapeHtml(total)} 个项目</b>
        <p>${escapeHtml(analyzed)} 个已有分析快照，切换下拉框可恢复历史工作区。</p>
      </article>
      <article>
        <span>当前分析</span>
        <b>${escapeHtml(analysisLabel)}</b>
        <p>${escapeHtml(analysisHint)}</p>
      </article>
      <article>
        <span>变更记录</span>
        <b>${escapeHtml(compareSummary.total_rework_hours ?? 0)}h 返工</b>
        <p>${escapeHtml(state.compareResult ? `${compareSummary.added || 0} 新增，${compareSummary.modified || 0} 修改，${compareSummary.removed || 0} 删除` : "暂无版本对比记录")}</p>
      </article>
      <article>
        <span>历史知识库</span>
        <b>${escapeHtml(cases.length)} 条案例</b>
        <p>${escapeHtml(topTypes.length ? topTypes.map(([type, count]) => `${type}${count}`).join(" / ") : "点击初始化数据生成 100 条历史案例")}</p>
      </article>
      <article>
        <span>最近案例</span>
        <b>${escapeHtml(recentCases[0]?.case_type || "待初始化")}</b>
        <p>${escapeHtml(recentCases.length ? recentCases.map((item) => item.title).join("；") : "暂无历史过程资产")}</p>
      </article>
    </div>
  `;
}

async function loadProjectDetail(projectId, options = {}) {
  if (!projectId) return;
  const res = await fetch(`/api/projects/${projectId}`);
  const project = await res.json();
  hydrateProjectDetail(project, options);
}

function isPlainObject(value) {
  return Boolean(value && typeof value === "object" && !Array.isArray(value));
}

function sanitizePmData(value) {
  if (typeof value === "string") return sanitizePmCopy(value);
  if (Array.isArray(value)) return value.map((item) => sanitizePmData(item));
  if (isPlainObject(value)) {
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, sanitizePmData(item)]));
  }
  return value;
}

function hydrateProjectDetail(project, options = {}) {
  if (!project || project.error) return false;
  state.currentProjectId = Number(project.project_id);
  localStorage.setItem(`${STORAGE_KEY}_project_id`, String(state.currentProjectId));
  if (options.hydrate && project.analysis) {
    state.result = project.analysis;
    state.compareResult = project.compare || null;
    state.markdownReport = state.result?.markdown_report || "";
    state.reqevaluations = isPlainObject(state.result?.reqeval_results) ? sanitizePmData(state.result.reqeval_results) : {};
    state.selectedReqId = state.result?.review_queue?.[0]?.req_id || state.result?.requirements?.[0]?.req_id || null;
    state.kanban = isPlainObject(project.kanban) ? project.kanban : {};
    state.pmEdits = isPlainObject(project.pm_edits) ? sanitizePmData(project.pm_edits) : {};
    els.prdInput.value = project.prd_text || "";
    initializeKanban();
    initializePmEdits();
    renderAll();
    return true;
  } else if (options.hydrate && project.prd_text) {
    els.prdInput.value = project.prd_text;
  }
  renderProjectOverview();
  return false;
}

async function switchProject(projectId) {
  await saveProjectSnapshot();
  state.result = null;
  state.compareResult = null;
  state.markdownReport = "";
  state.kanban = {};
  state.pmEdits = {};
  state.refined = {};
  state.reqevaluations = {};
  state.assignmentOverrides = {};
  await loadProjectDetail(projectId, { hydrate: true });
  await loadQualityRuns();
  renderProjectSelect();
  renderAll();
  toast("项目已切换");
}

async function createProject() {
  const name = window.prompt("请输入项目名称", "新建软件项目");
  if (!name) return;
  const res = await fetch("/api/projects/create", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, description: "PM 工作台新建项目" }),
  });
  const project = await res.json();
  await loadProjects();
  await switchProject(Number(project.project_id));
}

async function resetMockData() {
  const res = await fetch("/api/mock-data/reset", { method: "POST" });
  const data = await res.json();
  state.projects = data.projects_list || [];
  state.currentProjectId = preferredProjectId();
  state.result = null;
  state.compareResult = null;
  renderProjectSelect();
  await loadProjectDetail(state.currentProjectId, { hydrate: true });
  await loadKnowledgeCases();
  await loadQualityRuns();
  toast(`模拟数据已初始化：已生成 ${data.knowledge_cases || 0} 条历史案例`);
}

async function importJavaeeCase() {
  setQualityLoading(true, "导入中...");
  try {
    const res = await fetch("/api/cases/javaee/import", { method: "POST" });
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || "导入失败");
    state.projects = data.projects || [];
    state.currentProjectId = Number(data.project?.project_id || state.currentProjectId);
    renderProjectSelect();
    await loadProjectDetail(state.currentProjectId, { hydrate: true });
    await loadKnowledgeCases();
    await loadQualityRuns();
    state.activeView = "quality";
    applyActiveView();
    saveWorkspace();
    toast(`智考云案例已导入：${data.cases_imported || 0} 条知识资产`);
  } catch (error) {
    toast(error.message || "JavaEE 案例导入失败");
  } finally {
    setQualityLoading(false);
  }
}

async function loadQualityPreflight() {
  try {
    const res = await fetch("/api/quality/preflight");
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || "预检失败");
    state.qualityPreflight = data;
    renderQualityCenter();
  } catch (error) {
    state.qualityPreflight = {
      ok: false,
      checks: [{ key: "preflight", label: "质量中心预检", status: "error", detail: error.message || "预检失败", action: "请确认后端服务正常运行。" }],
      summary: { errors: 1, warnings: 0, ready_tests: 0 },
    };
    renderQualityCenter();
  }
}

async function loadQualityRuns() {
  if (!state.currentProjectId) {
    state.qualityRuns = [];
    state.selectedQualityRun = null;
    renderQualityCenter();
    return;
  }
  try {
    const res = await fetch(`/api/quality/runs?project_id=${encodeURIComponent(state.currentProjectId)}&limit=12`);
    const data = await res.json();
    state.qualityRuns = data.runs || [];
    if (!state.selectedQualityRun && state.qualityRuns.length) {
      state.selectedQualityRun = state.qualityRuns[0];
    }
    renderQualityCenter();
  } catch {
    state.qualityRuns = [];
    renderQualityCenter();
  }
}

async function runQualityTest() {
  if (!state.currentProjectId) {
    toast("请先选择或创建项目");
    return;
  }
  const testType = els.qualityTestType.value;
  const scenario = els.qualityScenario.value.trim();
  setQualityLoading(true, "运行中...");
  state.qualityTab = "log";
  state.selectedQualityRun = {
    status: "running",
    test_type: qualityTypeLabel(testType),
    log_text: "质量验收正在执行，请稍候...",
    generated_code: "",
    ai_report: "",
  };
  renderQualityCenter();
  try {
    const res = await fetch("/api/quality/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        project_id: state.currentProjectId,
        test_type: testType,
        scenario,
      }),
    });
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || "测试执行失败");
    state.selectedQualityRun = data;
    state.qualityTab = "report";
    await loadQualityRuns();
    await loadQualityPreflight();
    toast(qualityRunSucceeded(data) ? "质量验收完成" : "质量验收未通过，请查看结论");
  } catch (error) {
    state.qualityTab = "report";
    state.selectedQualityRun = {
      status: "failed",
      test_type: qualityTypeLabel(testType),
      log_text: error.message || "测试执行失败",
      error_message: error.message || "",
    };
    renderQualityCenter();
    toast(error.message || "质量验收执行失败");
  } finally {
    setQualityLoading(false);
  }
}

async function loadSample() {
  const res = await fetch("/api/sample");
  const data = await res.json();
  els.prdInput.value = data.text || "";
  setInputDrawerOpen(true);
  toast("示例 PRD 已载入");
}

async function loadCompareSample() {
  const res = await fetch("/api/sample");
  const data = await res.json();
  const oldText = data.text || "";
  const oldVersion = oldText.replace(/REQ-AUTH-004[^\n]*/, "REQ-AUTH-004：系统登录页面应支持用户完成登录。");
  const newVersion = oldText
    .replace(/REQ-AUTH-004[^\n]*/, "REQ-AUTH-004：系统登录页面应在 3 秒内完成首屏加载，并支持验证码错误、账号锁定等异常提示。")
    .replace(/REQ-ROOM-001[^\n]*/, "REQ-ROOM-001：学生和教师可以按教学楼、日期、时间段、容量筛选可预约教室。\nREQ-ROOM-007：用户可以收藏常用筛选条件，系统应在下次进入预约页面时自动恢复。");
  els.oldPrdInput.value = oldVersion;
  els.newPrdInput.value = newVersion;
  toast("已生成旧版/新版 PRD 样例");
}

function handleFile(event) {
  const file = event.target.files?.[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    els.prdInput.value = String(reader.result || "");
    toast(`已导入：${file.name}`);
  };
  reader.readAsText(file, "utf-8");
}

async function analyze() {
  const text = els.prdInput.value.trim();
  if (!text) {
    toast("请先输入或载入 PRD 文档");
    return;
  }

  setLoading(true);
  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text,
        use_llm: DEFAULT_ANALYSIS_USE_LLM,
        max_requirements: DEFAULT_ANALYSIS_REQUIREMENT_LIMIT,
        project_id: state.currentProjectId,
      }),
    });
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || "分析失败");
    state.result = data;
    state.markdownReport = data.markdown_report || "";
    state.reqevaluations = {};
    state.selectedReqId = data.review_queue?.[0]?.req_id || data.requirements?.[0]?.req_id || null;
    initializeKanban();
    initializePmEdits();
    state.inputDrawerOpen = false;
    renderAll();
    saveWorkspace();
    saveProjectSnapshot();
    toast(data.llm_mode === "local-fallback" ? "本地规则分析完成" : "智能增强分析完成");
  } catch (error) {
    toast(error.message || "分析失败");
  } finally {
    setLoading(false);
  }
}

async function compareVersions() {
  const oldText = els.oldPrdInput.value.trim();
  const newText = els.newPrdInput.value.trim();
  if (!oldText || !newText) {
    toast("请同时输入旧版和新版 PRD");
    return;
  }
  setCompareLoading(true);
  try {
    const res = await fetch("/api/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        old_text: oldText,
        new_text: newText,
        use_llm: false,
        max_requirements: 30,
        project_id: state.currentProjectId,
      }),
    });
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || "版本对比失败");
    state.compareResult = data;
    renderVersionCompare();
    renderProjectOverview();
    saveWorkspace();
    saveProjectSnapshot();
    toast("版本对比完成");
  } catch (error) {
    toast(error.message || "版本对比失败");
  } finally {
    setCompareLoading(false);
  }
}

function renderAll() {
  renderProjectOverview();
  renderPmActionCenter();
  renderMetrics();
  renderReviewQueue();
  renderRequirements();
  renderPlanCenter();
  renderHistoryEvidence();
  renderAssignments();
  renderQualityCenter();
  renderPmDecision();
  renderCollaboration();
  renderSelected();
  renderReqevalPanel();
  renderEditableCenter();
  applyInputDrawer();
  applyActiveView();
  applyQualityTab();
  els.downloadMdBtn.disabled = !state.result;
}

function renderMetrics() {
  const dashboard = state.result?.pm_dashboard || {};
  const summary = state.result?.summary || {};
  const health = Number(dashboard.health_score ?? 0);
  els.metrics.health.textContent = health || "-";
  els.metrics.healthLabel.textContent = dashboard.health_label || "待分析";
  els.healthRing.style.setProperty("--score", String(health));
  els.healthRing.dataset.level = health >= 85 ? "good" : health >= 70 ? "warn" : "bad";
  els.metrics.review.textContent = dashboard.review_queue_count ?? "-";
  els.metrics.highRisk.textContent = dashboard.high_risk_count ?? "-";
  els.metrics.scope.textContent = dashboard.unclear_scope_count ?? "-";
  els.metrics.hours.textContent = dashboard.estimated_hours ? `${dashboard.estimated_hours}h` : "-";
  els.metrics.coverage.textContent = `${dashboard.coverage_rate ?? summary.coverage_rate ?? 0}%`;
  els.metrics.evidence.textContent = state.knowledgeCases?.length || summary.rag_evidence || "-";
  els.nextAction.textContent = dashboard.next_action || "等待分析结果";
}

function renderReviewQueue() {
  const queue = state.result?.review_queue || [];
  els.reviewQueue.classList.remove("empty-state");
  if (!queue.length) {
    els.reviewQueue.innerHTML = `<p class="success-text">当前需求没有进入高优先级评审队列。</p>`;
    return;
  }
  els.reviewQueue.innerHTML = queue.map((item) => `
    <article class="review-item ${item.req_id === state.selectedReqId ? "active" : ""}" data-req-id="${escapeHtml(item.req_id)}">
      <div class="item-top">
        <b>${escapeHtml(item.req_id)}</b>
        <span class="chip ${priorityClass(item.priority)}">${escapeHtml(item.priority)}</span>
      </div>
      <div class="item-title">${escapeHtml(item.issue_type || "需求评审")}</div>
      <p>${escapeHtml(item.reason || "")}</p>
      <div class="item-meta">
        <span>${escapeHtml(item.owner_role || "产品经理")}</span>
        <span class="risk ${riskToClass(item.risk_level)}">${escapeHtml(item.risk_level || "低")}风险</span>
      </div>
    </article>
  `).join("");
  bindReqClicks(els.reviewQueue);
}

function renderRequirements() {
  const reqs = state.result?.requirements || [];
  const audits = auditByReq();
  els.requirementList.classList.remove("empty-state");
  if (!reqs.length) {
    els.requirementList.innerHTML = "<p>暂无需求。</p>";
    return;
  }
  els.requirementList.innerHTML = reqs.map((req) => {
    const audit = audits[req.req_id] || {};
    const active = req.req_id === state.selectedReqId ? "active" : "";
    const issueCount = normalizedIssues(audit).length;
    return `
      <article class="requirement-item ${active}" data-req-id="${escapeHtml(req.req_id)}">
        <div class="item-top">
          <b>${escapeHtml(req.req_id)}</b>
          <span class="risk ${riskToClass(audit.risk_level)}">${escapeHtml(audit.risk_level || "低")}</span>
        </div>
        <p>${highlightVagueWords(escapeHtml(req.content || ""))}</p>
        <div class="item-meta">
          <span>${escapeHtml(req.module || "通用模块")}</span>
          <span>质量 ${escapeHtml(String(audit.audit_score ?? "-"))} · ${issueCount} 问题</span>
        </div>
      </article>
    `;
  }).join("");
  bindReqClicks(els.requirementList);
}

function bindReqClicks(root) {
  root.querySelectorAll("[data-req-id]").forEach((item) => {
    item.addEventListener("click", () => {
      const reqId = item.dataset.reqId;
      if (!reqId || reqId === state.selectedReqId) return;
      state.selectedReqId = reqId;
      renderReviewQueue();
      renderRequirements();
      renderPlanCenter();
      renderPmDecision();
      renderCollaboration();
      renderSelected();
      renderReqevalPanel();
      renderEditableCenter();
      renderHistoryEvidence();
      saveWorkspace();
    });
  });
}

function renderPlanCenter() {
  renderWbsPlan();
  renderGanttPlan();
  renderChangeImpact();
  renderStakeholders();
  renderDocumentSections();
  renderControlTower();
}

function renderWbsPlan() {
  const rows = state.result?.wbs_plan || [];
  els.wbsCount.textContent = `${rows.length} 阶段`;
  els.wbsPanel.classList.remove("empty-state");
  if (!rows.length) {
    els.wbsPanel.innerHTML = "<p>暂无 WBS。</p>";
    return;
  }
  els.wbsPanel.innerHTML = rows.map((item) => `
    <article class="wbs-item">
      <div class="item-top">
        <b>${escapeHtml(item.phase_id)} · ${escapeHtml(item.phase)}</b>
        <span>${escapeHtml(item.estimated_hours || 0)}h</span>
      </div>
      <div class="wbs-progress"><i style="width:${Math.max(6, Number(item.workload_ratio || 0))}%"></i></div>
      <p>${escapeHtml(item.deliverable || "")}</p>
      <div class="item-meta">
        <span>${escapeHtml(item.owner || "")}</span>
        <span>${escapeHtml(item.workload_ratio || 0)}%</span>
      </div>
    </article>
  `).join("");
}

function renderGanttPlan() {
  const rows = state.result?.gantt_plan || [];
  const maxWeek = Math.max(...rows.map((item) => Number(item.end_week || 0)), 0);
  els.ganttWeeks.textContent = `${maxWeek} 周`;
  els.ganttPanel.classList.remove("empty-state");
  if (!rows.length) {
    els.ganttPanel.innerHTML = "<p>暂无甘特图。</p>";
    return;
  }
  els.ganttPanel.innerHTML = `
    <div class="gantt-scale">
      ${Array.from({ length: maxWeek }, (_, index) => `<span>W${index + 1}</span>`).join("")}
    </div>
    ${rows.map((item) => {
      const start = Number(item.start_week || 1);
      const end = Number(item.end_week || start);
      const left = ((start - 1) / Math.max(maxWeek, 1)) * 100;
      const width = ((end - start + 1) / Math.max(maxWeek, 1)) * 100;
      return `
        <article class="gantt-row">
          <span>${escapeHtml(item.phase)}</span>
          <div class="gantt-track">
            <i style="left:${left}%; width:${Math.max(8, width)}%">${escapeHtml(item.duration_weeks)}周</i>
          </div>
        </article>
      `;
    }).join("")}
  `;
}

function renderChangeImpact() {
  const rows = prioritizeBySelected(state.result?.change_impact || []);
  els.changeImpactPanel.classList.remove("empty-state");
  if (!rows.length) {
    els.changeImpactPanel.innerHTML = "<p>暂无变更影响。</p>";
    return;
  }
  els.changeImpactPanel.innerHTML = rows.slice(0, 5).map((item) => `
    <article class="compact-item ${item.req_id === state.selectedReqId ? "active" : ""}">
      <div class="item-top">
        <b>${escapeHtml(item.req_id)}</b>
        <span class="risk ${riskToClass(item.impact_level)}">${escapeHtml(item.impact_level || "低")}</span>
      </div>
      <p>${escapeHtml(item.impacted_objects || "")}</p>
      <div class="item-meta">
        <span>${escapeHtml(item.affected_tasks || 0)} 任务 · ${escapeHtml(item.affected_test_cases || 0)} 用例</span>
        <span>+${escapeHtml(item.estimated_rework_hours || 0)}h</span>
      </div>
    </article>
  `).join("");
}

function renderStakeholders() {
  const rows = state.result?.stakeholder_matrix || [];
  els.stakeholderPanel.classList.remove("empty-state");
  if (!rows.length) {
    els.stakeholderPanel.innerHTML = "<p>暂无沟通矩阵。</p>";
    return;
  }
  els.stakeholderPanel.innerHTML = rows.slice(0, 6).map((item) => `
    <article class="compact-item">
      <div class="item-top">
        <b>${escapeHtml(item.stakeholder || "")}</b>
        <span>${escapeHtml(item.communication_cadence || "")}</span>
      </div>
      <p>${escapeHtml(item.expectation || "")}</p>
      <div class="item-meta">
        <span>${escapeHtml(item.communication_artifact || "")}</span>
        <span>${escapeHtml(item.influence || "中")}影响</span>
      </div>
    </article>
  `).join("");
}

function renderDocumentSections() {
  const rows = state.result?.document_sections || [];
  els.docSectionsPanel.classList.remove("empty-state");
  if (!rows.length) {
    els.docSectionsPanel.innerHTML = "<p>暂无文档草稿。</p>";
    return;
  }
  els.docSectionsPanel.innerHTML = rows.map((item) => `
    <article class="compact-item doc-item">
      <div class="item-top">
        <b>${escapeHtml(item.section || "")}</b>
      </div>
      <p>${escapeHtml(item.content || "")}</p>
    </article>
  `).join("");
}

function renderControlTower() {
  const tower = state.result?.control_tower || null;
  els.controlTowerPanel.classList.remove("empty-state");
  if (!tower) {
    els.controlTowerPanel.innerHTML = "<p>暂无预算预警。</p>";
    return;
  }
  const statusClass = tower.status?.includes("红") ? "bad" : tower.status?.includes("黄") ? "warn" : "good";
  const drivers = tower.drivers || [];
  els.controlTowerPanel.innerHTML = `
    <div class="tower-head ${statusClass}">
      <div>
        <span>控制状态</span>
        <b>${escapeHtml(tower.status || "-")}</b>
      </div>
      <div class="tower-confidence">
        <span>置信度</span>
        <b>${escapeHtml(tower.confidence ?? 0)}%</b>
      </div>
    </div>
    <div class="tower-metrics">
      ${towerMetric("SPI", tower.spi, "进度绩效")}
      ${towerMetric("CPI", tower.cpi, "成本绩效")}
      ${towerMetric("超支", `${tower.overrun_probability ?? 0}%`, "概率")}
      ${towerMetric("延期", `${tower.delay_probability ?? 0}%`, "概率")}
    </div>
    <div class="monte-row">
      ${monteBar("P50", tower.p50_hours, tower.baseline_hours)}
      ${monteBar("P80", tower.p80_hours, tower.baseline_hours)}
      ${monteBar("P95", tower.p95_hours, tower.baseline_hours)}
    </div>
    <p class="tower-action">${escapeHtml(tower.recommendation || "")}</p>
    <div class="driver-list">
      ${drivers.map((item) => `<span>${escapeHtml(item)}</span>`).join("")}
    </div>
  `;
}

function towerMetric(label, value, sub) {
  return `
    <div class="tower-metric">
      <span>${escapeHtml(label)}</span>
      <b>${escapeHtml(value ?? "-")}</b>
      <small>${escapeHtml(sub)}</small>
    </div>
  `;
}

function monteBar(label, hours, baseline) {
  const ratio = Math.max(12, Math.min(100, (Number(hours || 0) / Math.max(Number(baseline || 1), 1)) * 70));
  return `
    <div class="monte-item">
      <div><b>${escapeHtml(label)}</b><span>${escapeHtml(hours || 0)}h</span></div>
      <i style="width:${ratio}%"></i>
    </div>
  `;
}

function renderHistoryEvidence() {
  const rows = prioritizeBySelected(state.result?.historical_evidence || []);
  els.historyEvidencePanel.classList.remove("empty-state");
  if (!rows.length) {
    const caseCount = state.knowledgeCases?.length || 0;
    const topTypes = Object.entries(knowledgeTypeStats()).slice(0, 4);
    els.historyEvidencePanel.innerHTML = `
      <div class="knowledge-empty">
        <b>${escapeHtml(caseCount || 0)} 条历史案例待召回</b>
        <p>${escapeHtml(caseCount ? "载入 PRD 并开始分析后，系统会从历史需求、变更、缺陷、测试资产和风险案例中召回相似证据。" : "点击“初始化”生成 100 条模拟历史案例后，再进行历史案例增强分析。")}</p>
        <div class="knowledge-type-row">
          ${topTypes.map(([type, count]) => `<span>${escapeHtml(type)} ${escapeHtml(count)}</span>`).join("")}
        </div>
      </div>
    `;
    return;
  }
  const highImpact = rows.filter((item) => item.impact_level === "高").length;
  const reworkHours = rows.reduce((sum, item) => sum + Number(item.rework_hours || 0), 0);
  const topCase = rows[0] || {};
  const selectedReq = selectedRequirement();
  const selectedLabel = selectedReq?.req_id ? `${selectedReq.req_id} · ${selectedReq.module || "通用模块"}` : "当前选中需求";
  els.historyEvidencePanel.innerHTML = `
    <div class="history-decision-strip">
      <article class="history-decision-card ${highImpact ? "warning" : "ok"}">
        <span>PM 可引用结论</span>
        <b>${escapeHtml(highImpact ? "存在相似高影响案例" : "未集中出现高影响案例")}</b>
        <p>${escapeHtml(highImpact ? `建议在评审会上先确认范围边界和回归范围，避免重复返工。` : "可按常规评审推进，同时保留验收口径和截图证据。")}</p>
      </article>
      <article class="history-decision-card">
        <span>参考对象</span>
        <b>${escapeHtml(selectedLabel)}</b>
        <p>${escapeHtml(topCase.title ? `最相似案例：${topCase.title}` : "暂无重点案例")}</p>
      </article>
      <article class="history-decision-card">
        <span>历史返工量</span>
        <b>${escapeHtml(String(reworkHours))}h</b>
        <p>${escapeHtml(`已召回 ${rows.length} 条相似过程资产，可作为排期缓冲参考。`)}</p>
      </article>
    </div>
    <div class="history-grid">
      ${rows.slice(0, 8).map((item) => `
        <article class="history-card ${item.req_id === state.selectedReqId ? "active" : ""}">
          <div class="item-top">
            <b>${escapeHtml(item.case_id || item.doc_id || "")}</b>
            <span class="risk ${riskToClass(item.impact_level)}">${escapeHtml(item.impact_level || "中")}影响</span>
          </div>
          <div class="item-title">${escapeHtml(item.title || "")}</div>
          <p>${escapeHtml(item.excerpt || "")}</p>
          <div class="item-meta">
            <span>${escapeHtml(item.case_type || "历史案例")} · ${escapeHtml(item.module || "")}</span>
            <span>${escapeHtml(item.rework_hours || 0)}h返工</span>
          </div>
          <p class="history-action">${escapeHtml(item.recommended_action || item.match_reason || "")}</p>
        </article>
      `).join("")}
    </div>
  `;
}

function renderAssignments() {
  const assignment = state.result?.assignment_recommendations || {};
  renderTeamProfiles(assignment.team_load || []);
  const rows = assignment.recommendations || [];
  els.assignmentPanel.classList.remove("empty-state");
  if (!rows.length) {
    els.assignmentPanel.innerHTML = "<p>暂无派工建议。初始化模拟数据并完成分析后会生成推荐负责人。</p>";
    return;
  }
  els.assignmentPanel.innerHTML = `
    <div class="assignment-summary">
      <span>任务 ${escapeHtml(assignment.summary?.tasks || 0)}</span>
      <span>平均推荐分 ${escapeHtml(assignment.summary?.avg_recommendation_score || 0)}</span>
      <span>PM已确认 ${escapeHtml(assignment.summary?.confirmed || 0)}</span>
      <span>负载为当前项目模拟排入后的结果</span>
    </div>
    <div class="assignment-list">
      ${rows.slice(0, 12).map((item) => assignmentRow(item)).join("")}
    </div>
  `;
  els.assignmentPanel.querySelectorAll("[data-save-assignment]").forEach((btn) => {
    btn.addEventListener("click", () => saveAssignment(btn.dataset.taskId, "edited"));
  });
  els.assignmentPanel.querySelectorAll("[data-confirm-assignment]").forEach((btn) => {
    btn.addEventListener("click", () => saveAssignment(btn.dataset.taskId, "confirmed"));
  });
}

function renderTeamProfiles(loadRows) {
  const members = state.result?.team_members || [];
  els.teamProfilePanel.classList.remove("empty-state");
  if (!members.length) {
    els.teamProfilePanel.innerHTML = "<p>暂无团队成员。点击“初始化数据”生成模拟团队画像。</p>";
    return;
  }
  const loadMap = Object.fromEntries((loadRows || []).map((item) => [item.member_id, item]));
  els.teamProfilePanel.innerHTML = `
    <div class="team-grid">
      ${members.map((member) => {
        const load = loadMap[member.member_id] || {};
        const rate = Number(load.load_rate || ((member.current_load_hours || 0) / Math.max(member.weekly_capacity_hours || 1, 1) * 100));
        const planned = Number(load.planned_hours || 0);
        return `
          <article class="member-card ${rate > 100 ? "overload" : rate > 85 ? "busy" : ""}">
            <div class="item-top">
              <b>${escapeHtml(member.name)}</b>
              <span>${escapeHtml(member.role)}</span>
            </div>
            <div class="load-line"><i style="width:${Math.min(rate, 120)}%"></i></div>
            <div class="item-meta">
              <span>${escapeHtml(load.total_load_hours ?? member.current_load_hours)} / ${escapeHtml(member.weekly_capacity_hours)}h</span>
              <span>${escapeHtml(load.status || "可用")}</span>
            </div>
            <div class="load-detail">
              <span>当前 ${escapeHtml(member.current_load_hours || 0)}h</span>
              <span>建议新增 ${escapeHtml(planned)}h</span>
            </div>
            <p>${escapeHtml((member.skills || []).slice(0, 4).join("、"))}</p>
          </article>
        `;
      }).join("")}
    </div>
  `;
}

function assignmentRow(item) {
  const assigned = item.pm_assignment || {};
  const candidates = item.candidates || [];
  const select = `
    <select class="assign-owner" data-field="owner" data-task-id="${escapeHtml(item.task_id)}">
      ${candidates.map((candidate) => `
        <option value="${escapeHtml(candidate.member_id)}|${escapeHtml(candidate.name)}" ${candidate.member_id === assigned.member_id ? "selected" : ""}>
          ${escapeHtml(candidate.name)} · ${escapeHtml(candidate.score)}分
        </option>
      `).join("")}
    </select>
  `;
  return `
    <article class="assignment-item" data-task-id="${escapeHtml(item.task_id)}">
      <div class="item-top">
        <b>${escapeHtml(item.task_id)}</b>
        <span class="chip ${priorityClass(item.priority)}">${escapeHtml(item.priority || "中")}</span>
      </div>
      <p>${escapeHtml(item.title || "")}</p>
      <div class="assignment-edit">
        ${select}
        <input class="assign-hours" data-field="hours" value="${escapeHtml(assigned.estimated_hours || item.estimated_hours || 0)}" type="number" min="1" />
        <input class="assign-note" data-field="note" value="${escapeHtml(assigned.note || "")}" placeholder="PM备注" />
      </div>
      <div class="item-meta">
        <span>系统推荐：${escapeHtml(item.recommended_owner || "")} · ${escapeHtml(item.recommendation_score || 0)}分</span>
        <span>${escapeHtml(assignmentStatusLabel(assigned.status))}</span>
      </div>
      <p class="assign-reason">${escapeHtml(item.reason || "")}</p>
      <div class="assignment-actions">
        <button class="tab-btn" data-save-assignment data-task-id="${escapeHtml(item.task_id)}" type="button">保存修订</button>
        <button class="tab-btn primary-tab" data-confirm-assignment data-task-id="${escapeHtml(item.task_id)}" type="button">确认派工</button>
      </div>
    </article>
  `;
}

function renderQualityCenter() {
  if (!els.qualityPreflightPanel) return;
  const project = currentProject();
  const preflight = state.qualityPreflight;
  const summary = preflight?.summary || {};
  const latest = state.selectedQualityRun || state.qualityRuns[0] || null;
  els.qualityProjectName.textContent = project?.name || "-";
  els.qualityEnvStatus.textContent = preflight ? (preflight.ok ? "可执行" : "需处理") : "未预检";
  els.qualityEnvSummary.textContent = preflight
    ? `${summary.ready_tests || 0} 类测试可执行，${summary.errors || 0} 个错误，${summary.warnings || 0} 个提醒`
    : "等待环境检查。";
  els.qualityPreflightSummary.textContent = preflight
    ? `${summary.errors || 0} 错误 · ${summary.warnings || 0} 提醒`
    : "未检查";
  els.qualityLastStatus.textContent = latest ? qualityStatusLabel(latest.status) : "-";
  els.qualityLastMeta.textContent = latest
    ? `${qualityTypeLabel(latest.test_type) || "-"} · ${latest.started_at || "刚刚"}`
    : "暂无验收记录。";

  renderQualityPreflight(preflight);
  renderQualityDecision(preflight, latest, summary);
  renderQualityRunDetail(latest);
  renderQualityRuns();
  els.qualityRunBtn.disabled = state.qualityLoading;
  els.qualityRunBtn.textContent = state.qualityLoading ? "执行中..." : "生成验收记录";
  applyQualityTab();
}

function renderQualityDecision(preflight, latest, summary) {
  if (!els.qualityDecisionPanel) return;
  const checks = preflight?.checks || [];
  const blockers = checks.filter((item) => qualityClass(item.status) === "bad");
  const warnings = checks.filter((item) => qualityClass(item.status) === "warn");
  const readyTests = Number(summary?.ready_tests || 0);
  const latestOk = latest ? qualityRunSucceeded(latest) : false;
  let verdict = {
    label: "待形成结论",
    title: "尚未形成验收判断",
    detail: "先完成验收准备检查，再至少执行一次核心业务验收。",
    tone: "warn",
  };

  if (preflight && blockers.length) {
    verdict = {
      label: "暂缓提交",
      title: "存在验收阻塞项",
      detail: `当前有 ${blockers.length} 个阻塞项，需处理后再进入提交或演示验收。`,
      tone: "bad",
    };
  } else if (latest && latestOk) {
    verdict = {
      label: "可进入验收",
      title: "最近一次验收已通过",
      detail: "可将结论、截图和历史记录放入交付材料，继续关注变更回归范围。",
      tone: "ok",
    };
  } else if (latest && !latestOk) {
    verdict = {
      label: "需复核",
      title: "最近一次验收未通过",
      detail: "请先查看验收结论和过程记录，确认阻塞原因、责任人和复验时间。",
      tone: "bad",
    };
  } else if (preflight?.ok) {
    verdict = {
      label: "可发起验收",
      title: "验收准备已满足",
      detail: `已有 ${readyTests} 类验收可执行，建议优先覆盖登录、权限和核心业务流程。`,
      tone: "ok",
    };
  }

  const nextItems = [];
  if (!preflight) nextItems.push("完成验收准备检查");
  if (blockers.length) nextItems.push(`处理 ${blockers.length} 个阻塞项`);
  if (warnings.length) nextItems.push(`确认 ${warnings.length} 个提醒不影响提交`);
  if (!latest) nextItems.push("执行一次核心流程验收并保存截图");
  if (latest && !latestOk) nextItems.push("指定责任人修复后安排复验");
  if (latestOk) nextItems.push("把验收结论和截图纳入项目报告");

  const blockerText = blockers.slice(0, 2).map((item) => qualityCheckPmLabel(item.label || item.key)).join("、") || "暂无";
  const latestText = latest
    ? `${qualityTypeLabel(latest.test_type)} · ${qualityStatusLabel(latest.status)}`
    : "尚未执行";

  els.qualityDecisionPanel.classList.remove("empty-state");
  els.qualityDecisionPanel.innerHTML = `
    <div class="quality-decision-grid">
      <article class="quality-verdict ${escapeHtml(verdict.tone)}">
        <span>${escapeHtml(verdict.label)}</span>
        <b>${escapeHtml(verdict.title)}</b>
        <p>${escapeHtml(verdict.detail)}</p>
      </article>
      <article>
        <span>阻塞项</span>
        <b>${escapeHtml(String(blockers.length))}</b>
        <p>${escapeHtml(blockerText)}</p>
      </article>
      <article>
        <span>最近验收</span>
        <b>${escapeHtml(latestText)}</b>
        <p>${escapeHtml(latest?.started_at || "等待执行")}</p>
      </article>
      <article>
        <span>下一步动作</span>
        <b>${escapeHtml(nextItems[0] || "持续监控")}</b>
        <p>${nextItems.slice(1, 3).map((item) => escapeHtml(item)).join("；") || "暂无新增动作"}</p>
      </article>
    </div>
  `;
}

function renderQualityPreflight(preflight) {
  if (!preflight) {
    els.qualityPreflightPanel.classList.add("empty-state");
    els.qualityPreflightPanel.innerHTML = "<p>点击重新预检，检查验收所需服务、案例数据和截图留痕条件。</p>";
    return;
  }
  const checks = preflight.checks || [];
  els.qualityPreflightPanel.classList.remove("empty-state");
  els.qualityPreflightPanel.innerHTML = `
    <div class="quality-check-grid">
      ${checks.map((item) => `
        <article class="quality-check ${qualityClass(item.status)}">
          <div class="item-top">
            <b>${escapeHtml(qualityCheckPmLabel(item.label || item.key))}</b>
            <span>${escapeHtml(qualityCheckLabel(item.status))}</span>
          </div>
          <p>${escapeHtml(qualityCheckPmDetail(item))}</p>
          <small>${escapeHtml(qualityCheckPmAction(item))}</small>
        </article>
      `).join("")}
    </div>
  `;
}

function renderQualityRunDetail(run) {
  const emptyText = "暂无过程记录。";
  els.qualityRunStatus.textContent = run ? qualityStatusLabel(run.status) : "等待执行";
  els.qualityLogPanel.classList.toggle("empty-state", !run?.log_text);
  els.qualityLogPanel.textContent = sanitizePmCopy(run?.log_text || emptyText);
  els.qualityCodePanel.classList.toggle("empty-state", !run?.generated_code);
  els.qualityCodePanel.textContent = sanitizePmCopy(run?.generated_code || "暂无可复用资料。");
  els.qualityReportPanel.classList.toggle("empty-state", !run?.ai_report);
  els.qualityReportPanel.innerHTML = run?.ai_report
    ? `<div class="quality-report-text">${escapeHtml(run.ai_report).replaceAll("\n", "<br>")}</div>`
    : "<p>执行后生成面向 PM 的验收结论。</p>";
  if (run?.screenshot_path) {
    els.qualityScreenshotPanel.classList.remove("empty-state");
    els.qualityScreenshotPanel.innerHTML = `
      <img src="/api/quality/screenshots/${encodeURIComponent(run.screenshot_path)}" alt="质量验收截图" />
      <p>${escapeHtml(displayFileName(run.screenshot_path))} 已归档为验收证据。</p>
    `;
  } else {
    els.qualityScreenshotPanel.classList.add("empty-state");
    els.qualityScreenshotPanel.innerHTML = "<p>验收结束后显示截图。</p>";
  }
}

function renderQualityRuns() {
  const runs = state.qualityRuns || [];
  if (!runs.length) {
    els.qualityRunsPanel.classList.add("empty-state");
    els.qualityRunsPanel.innerHTML = "<p>当前项目暂无测试记录。</p>";
    return;
  }
  els.qualityRunsPanel.classList.remove("empty-state");
  els.qualityRunsPanel.innerHTML = `
    <div class="quality-run-list">
      ${runs.map((run) => `
        <button class="quality-run-item ${state.selectedQualityRun?.run_id === run.run_id ? "active" : ""}" data-run-id="${escapeHtml(run.run_id)}" type="button">
          <span class="quality-run-dot ${qualityClass(run.status)}"></span>
          <b>${escapeHtml(qualityTypeLabel(run.test_type) || "-")}</b>
          <small>${escapeHtml(qualityStatusLabel(run.status))} · ${escapeHtml(run.duration_seconds || 0)}s</small>
          <em>${escapeHtml(run.started_at || "")}</em>
        </button>
      `).join("")}
    </div>
  `;
  els.qualityRunsPanel.querySelectorAll("[data-run-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const run = runs.find((item) => Number(item.run_id) === Number(btn.dataset.runId));
      state.selectedQualityRun = run || null;
      state.qualityTab = "report";
      renderQualityCenter();
      saveWorkspace();
    });
  });
}

function setQualityLoading(loading, label = "") {
  state.qualityLoading = loading;
  if (els.qualityRunBtn) {
    els.qualityRunBtn.disabled = loading;
    els.qualityRunBtn.textContent = loading ? (label || "执行中...") : "生成验收记录";
  }
  if (els.importJavaeeCaseBtn) {
    els.importJavaeeCaseBtn.disabled = loading;
  }
}

function qualityRunSucceeded(run) {
  return ["completed", "success", "passed"].includes(String(run?.status || "").toLowerCase());
}

function qualityClass(status) {
  const value = String(status || "").toLowerCase();
  if (["ok", "completed", "success", "passed"].includes(value)) return "ok";
  if (["warning", "running", "blocked"].includes(value)) return "warn";
  return "bad";
}

function qualityCheckLabel(status) {
  return { ok: "通过", warning: "提醒", error: "错误" }[status] || status || "-";
}

function qualityCheckPmLabel(label) {
  const raw = String(label || "");
  const mappings = [
    ["JavaEE", "案例系统目录"],
    ["Playwright", "验收脚本目录"],
    ["Spring Boot", "后端演示服务"],
    ["Vue", "前端演示依赖"],
    ["Docker Compose", "基础服务配置"],
    ["Docker Desktop", "容器运行环境"],
    ["JDK", "Java 运行环境"],
    ["Java", "Java 运行环境"],
    ["Node.js", "前端运行环境"],
    ["npm", "前端包管理"],
    ["Maven", "构建工具"],
  ];
  const hit = mappings.find(([keyword]) => raw.includes(keyword));
  return hit ? hit[1] : raw || "检查项";
}

function qualityCheckPmDetail(item) {
  const detail = String(item?.detail || "");
  if (!detail) return "";
  const rawLabel = String(item?.label || item?.key || "");
  if (qualityClass(item?.status) === "ok" && qualityCheckPmLabel(rawLabel) !== rawLabel) {
    return "检查通过，可用于演示验收。";
  }
  if (qualityClass(item?.status) === "bad" && detail.includes("C:\\")) {
    return "本机未检测到该演示依赖，请确认外部案例工程是否已放到指定目录。";
  }
  return detail
    .replace(/C:\\[^。\\n]+/g, "本机指定目录")
    .replaceAll("Playwright", "验收脚本")
    .replaceAll("JavaEE", "案例系统")
    .replaceAll("Spring Boot", "后端服务")
    .replaceAll("Vue", "前端服务");
}

function qualityCheckPmAction(item) {
  const action = String(item?.action || "");
  if (!action) return "";
  if (qualityClass(item?.status) === "bad") {
    return "请先补齐该演示依赖，或在报告中说明该项为外部系统联动条件。";
  }
  return action
    .replaceAll("Playwright", "验收脚本")
    .replaceAll("JavaEE", "案例系统")
    .replaceAll("Spring Boot", "后端服务")
    .replaceAll("Vue", "前端服务");
}

function qualityStatusLabel(status) {
  return {
    running: "执行中",
    completed: "已完成",
    failed: "未通过",
    blocked: "预检阻断",
    ok: "通过",
  }[status] || status || "-";
}

function qualityTypeLabel(type) {
  return {
    "e2e-login": "登录验收流程",
    "ai-generated": "自定义验收场景",
    "junit-unit": "模块检查",
    "api-test": "接口联调验收",
    workflow: "业务流程验收",
  }[type] || type;
}

function displayFileName(path) {
  return String(path || "")
    .split(/[\\/]/)
    .filter(Boolean)
    .pop() || "截图";
}

async function saveAssignment(taskId, status) {
  const root = els.assignmentPanel.querySelector(`[data-task-id="${CSS.escape(taskId)}"]`);
  if (!root || !state.currentProjectId) return;
  const ownerValue = root.querySelector(".assign-owner")?.value || "|";
  const [owner_member_id, owner_name] = ownerValue.split("|");
  const payload = {
    project_id: state.currentProjectId,
    task_id: taskId,
    owner_member_id,
    owner_name,
    estimated_hours: Number(root.querySelector(".assign-hours")?.value || 0),
    note: root.querySelector(".assign-note")?.value || "",
    priority: (state.result?.assignment_recommendations?.recommendations || []).find((item) => item.task_id === taskId)?.priority || "",
    status,
  };
  const res = await fetch("/api/assignments/override", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (data.error) {
    toast(data.error);
    return;
  }
  toast(status === "confirmed" ? "PM 派工已确认" : "派工修订已保存");
  await reAnalyzeSilently();
}

async function reAnalyzeSilently() {
  if (!state.result || !els.prdInput.value.trim()) return;
  const res = await fetch("/api/analyze", {
    method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: els.prdInput.value.trim(),
        use_llm: false,
        max_requirements: DEFAULT_ANALYSIS_REQUIREMENT_LIMIT,
        project_id: state.currentProjectId,
      }),
  });
  const data = await res.json();
  if (!data.error) {
    state.result = data;
    state.markdownReport = data.markdown_report || "";
    renderAll();
    saveWorkspace();
  }
}

function renderPmDecision() {
  renderTaskBoard();
  renderRiskMatrix();
  renderQuestions();
  renderScopeControl();
}

function renderTaskBoard() {
  const tasks = state.result?.task_breakdown || [];
  els.taskCount.textContent = `${tasks.length} 项`;
  renderRoleLoad(tasks);
  const selected = tasks.filter((task) => task.req_id === state.selectedReqId);
  const rest = tasks.filter((task) => task.req_id !== state.selectedReqId);
  const display = [...selected, ...rest].slice(0, 12);
  els.taskBoard.classList.remove("empty-state");
  if (!display.length) {
    els.taskBoard.innerHTML = "<p>暂无任务拆解。</p>";
    return;
  }
  els.taskBoard.innerHTML = display.map((task) => `
    <article class="task-item ${task.req_id === state.selectedReqId ? "active" : ""}">
      <div class="item-top">
        <b>${escapeHtml(task.owner_role || "角色")}</b>
        <span>${escapeHtml(task.estimated_hours || 0)}h</span>
      </div>
      <p>${escapeHtml(task.title || "")}</p>
      <div class="item-meta">
        <span>${escapeHtml(task.req_id || "")}</span>
        <span>${escapeHtml(task.dependency || "无依赖")}</span>
      </div>
    </article>
  `).join("");
}

function renderRoleLoad(tasks) {
  const totals = tasks.reduce((acc, task) => {
    const role = task.owner_role || "未分配";
    acc[role] = (acc[role] || 0) + Number(task.estimated_hours || 0);
    return acc;
  }, {});
  const entries = Object.entries(totals).sort((a, b) => b[1] - a[1]);
  const max = Math.max(...entries.map(([, hours]) => hours), 1);
  els.roleLoad.innerHTML = entries.map(([role, hours]) => `
    <div class="role-row">
      <span>${escapeHtml(role)}</span>
      <div><i style="width:${Math.max(8, Math.round((hours / max) * 100))}%"></i></div>
      <b>${hours}h</b>
    </div>
  `).join("");
}

function renderRiskMatrix() {
  const matrix = state.result?.risk_matrix || {};
  const cellMap = new Map((matrix.cells || []).map((cell) => [`${cell.probability}-${cell.impact}`, cell]));
  const probabilities = ["高", "中", "低"];
  const impacts = ["低", "中", "高"];
  els.riskMatrix.classList.remove("empty-state");
  if (!matrix.cells) {
    els.riskMatrix.innerHTML = "<p>暂无风险矩阵。</p>";
    return;
  }
  let html = `<div class="matrix-corner">概率</div>${impacts.map((impact) => `<div class="matrix-axis">${impact}影响</div>`).join("")}`;
  probabilities.forEach((probability) => {
    html += `<div class="matrix-axis">${probability}</div>`;
    impacts.forEach((impact) => {
      const cell = cellMap.get(`${probability}-${impact}`) || { items: [] };
      const severity = cellSeverity(cell.items || []);
      html += `
        <div class="matrix-cell ${severity}">
          <b>${cell.items?.length || 0}</b>
          <span>${probability}/${impact}</span>
          <div class="tooltip">
            ${(cell.items || []).slice(0, 4).map((item) => `
              <strong>${escapeHtml(item.req_id)} · ${escapeHtml(item.module || "")}</strong>
              <p>${escapeHtml(item.reason || "")}</p>
            `).join("") || "<p>暂无风险项</p>"}
          </div>
        </div>
      `;
    });
  });
  els.riskMatrix.innerHTML = html;
}

function renderQuestions() {
  const questions = prioritizeBySelected(state.result?.clarification_questions || []);
  els.questionList.classList.remove("empty-state");
  if (!questions.length) {
    els.questionList.innerHTML = "<p>暂无澄清问题。</p>";
    return;
  }
  els.questionList.innerHTML = questions.slice(0, 8).map((item) => `
    <article class="question-item ${item.req_id === state.selectedReqId ? "active" : ""}" data-req-id="${escapeHtml(item.req_id || "")}">
      <div class="item-top">
        <b>${escapeHtml(item.req_id || "")}</b>
        <span class="chip ${item.priority === "高" ? "p0" : "p1"}">${escapeHtml(item.priority || "中")}</span>
      </div>
      <p>${escapeHtml(item.question || "")}</p>
      <div class="item-meta">
        <span>${escapeHtml(item.participants || "")}</span>
      </div>
    </article>
  `).join("");
  bindReqClicks(els.questionList);
}

function renderScopeControl() {
  const controls = prioritizeBySelected(state.result?.scope_control || []);
  els.scopeList.classList.remove("empty-state");
  if (!controls.length) {
    els.scopeList.innerHTML = "<p>暂无范围控制项。</p>";
    return;
  }
  els.scopeList.innerHTML = controls.slice(0, 8).map((item) => `
    <article class="scope-item ${item.req_id === state.selectedReqId ? "active" : ""}" data-req-id="${escapeHtml(item.req_id || "")}">
      <div class="item-top">
        <b>${escapeHtml(item.req_id || "")}</b>
        <span>${escapeHtml(item.problem || "")}</span>
      </div>
      <p>${escapeHtml(item.proposed_quantification || "")}</p>
      <div class="item-meta">
        <span>当前：${escapeHtml(item.current_phrase || "")}</span>
      </div>
    </article>
  `).join("");
  bindReqClicks(els.scopeList);
}

function renderCollaboration() {
  renderVersionCompare();
  renderKanban();
  renderRefinePanel();
  renderReqevalPanel();
  renderEditableCenter();
}

function renderVersionCompare() {
  const compare = state.compareResult?.version_compare;
  if (!compare) {
    els.compareSummary.textContent = "等待对比";
    els.versionComparePanel.classList.add("empty-state");
    els.versionComparePanel.innerHTML = "<p>在本页输入旧版和新版 PRD，系统会识别新增、删除、修改需求，并输出变更影响、返工工时和审批建议。</p>";
    return;
  }
  const summary = compare.summary || {};
  els.compareSummary.textContent = `${summary.added || 0} 新增 · ${summary.modified || 0} 修改 · ${summary.total_rework_hours || 0}h 返工`;
  els.versionComparePanel.classList.remove("empty-state");
  els.versionComparePanel.innerHTML = `
    <div class="compare-kpis">
      ${compareKpi("新增", summary.added, "added")}
      ${compareKpi("修改", summary.modified, "modified")}
      ${compareKpi("删除", summary.removed, "removed")}
      ${compareKpi("返工", `${summary.total_rework_hours || 0}h`, "work")}
    </div>
    <p class="compare-conclusion">${escapeHtml(summary.pm_conclusion || "")}</p>
    <div class="change-list">
      ${(compare.changes || []).filter((item) => item.status !== "unchanged").slice(0, 8).map((item) => `
        <article class="change-item ${escapeHtml(item.status)}">
          <div class="item-top">
            <b>${escapeHtml(item.req_id || item.new_req_id || item.old_req_id)}</b>
            <span class="risk ${riskToClass(item.impact_level)}">${escapeHtml(item.status_label)} · ${escapeHtml(item.impact_level)}影响</span>
          </div>
          <p>${escapeHtml(item.diff_summary || "")}</p>
          <div class="item-meta">
            <span>${escapeHtml(item.affected_objects || "")}</span>
            <span>+${escapeHtml(item.estimated_rework_hours || 0)}h</span>
          </div>
        </article>
      `).join("") || "<p>未发现明显变更。</p>"}
    </div>
  `;
}

function compareKpi(label, value, cls) {
  return `<div class="compare-kpi ${cls}"><span>${label}</span><b>${escapeHtml(value ?? 0)}</b></div>`;
}

function renderKanban() {
  const reqs = state.result?.requirements || [];
  if (!reqs.length) {
    els.kanbanSummary.textContent = "0 条需求";
    els.kanbanBoard.classList.add("empty-state");
    els.kanbanBoard.innerHTML = "<p>分析完成后，需求会进入评审闭环看板。</p>";
    return;
  }
  els.kanbanSummary.textContent = `${reqs.length} 条需求`;
  els.kanbanBoard.classList.remove("empty-state");
  const auditMap = auditByReq();
  els.kanbanBoard.innerHTML = KANBAN_STATUSES.map((status) => {
    const items = reqs.filter((req) => kanbanStatus(req.req_id) === status.key);
    return `
      <section class="kanban-column" data-status="${status.key}">
        <header>${status.label}<b>${items.length}</b></header>
        ${items.map((req) => {
          const audit = auditMap[req.req_id] || {};
          return `
            <article class="kanban-card ${req.req_id === state.selectedReqId ? "active" : ""}" data-req-id="${escapeHtml(req.req_id)}">
              <b>${escapeHtml(req.req_id)}</b>
              <p>${escapeHtml(req.content || "")}</p>
              <div class="kanban-actions">
                <button type="button" data-move="prev" data-req-id="${escapeHtml(req.req_id)}">←</button>
                <span class="risk ${riskToClass(audit.risk_level)}">${escapeHtml(audit.risk_level || "低")}</span>
                <button type="button" data-move="next" data-req-id="${escapeHtml(req.req_id)}">→</button>
              </div>
            </article>
          `;
        }).join("")}
      </section>
    `;
  }).join("");
  els.kanbanBoard.querySelectorAll("[data-req-id]").forEach((card) => {
    card.addEventListener("click", (event) => {
      if (event.target.matches("button")) return;
      state.selectedReqId = card.dataset.reqId;
      renderAll();
      saveWorkspace();
    });
  });
  els.kanbanBoard.querySelectorAll("[data-move]").forEach((btn) => {
    btn.addEventListener("click", () => moveKanban(btn.dataset.reqId, btn.dataset.move));
  });
}

function renderRefinePanel() {
  const req = selectedRequirement();
  if (!req.req_id) {
    els.refinePanel.classList.add("empty-state");
    els.refinePanel.innerHTML = "<p>选择需求后，在澄清问题中填写业务方回答，系统会生成补全后的需求。</p>";
    return;
  }
  const questions = (state.result?.clarification_questions || []).filter((item) => item.req_id === req.req_id);
  const primary = questions[0] || { question: "请补充该需求的量化指标、异常场景或验收边界。", participants: "产品经理、业务负责人、测试工程师" };
  const refined = state.refined[req.req_id];
  els.refinePanel.classList.remove("empty-state");
  els.refinePanel.innerHTML = `
    <article class="refine-card">
      <div class="item-top">
        <b>${escapeHtml(req.req_id)}</b>
        <span>${escapeHtml(primary.participants || "PM")}</span>
      </div>
      <p>${escapeHtml(primary.question || "")}</p>
      <textarea id="clarifyAnswer" class="pm-textarea" placeholder="填写业务方/PM 的澄清回答，例如：P95 响应时间小于 2 秒，最大并发 500。">${escapeHtml(refined?.pm_answer || "")}</textarea>
      <button id="refineBtn" class="primary-btn inline" type="button">生成补全需求</button>
      <div class="refined-result ${refined ? "" : "hidden"}">
        <span>补全后的需求</span>
        <p>${escapeHtml(refined?.refined_requirement || "")}</p>
      </div>
    </article>
  `;
  document.querySelector("#refineBtn").addEventListener("click", () => refineSelectedRequirement(primary));
}

async function refineSelectedRequirement(questionItem) {
  const req = selectedRequirement();
  const answer = document.querySelector("#clarifyAnswer")?.value.trim() || "";
  if (!answer) {
    toast("请先填写澄清回答");
    return;
  }
  els.refineStatus.textContent = "生成中...";
  try {
    const res = await fetch("/api/refine", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        requirement: req,
        question: questionItem.question,
        answer,
        contexts: state.result?.contexts?.[req.req_id] || [],
        use_llm: DEFAULT_USE_LLM,
      }),
    });
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || "需求补全失败");
    state.refined[req.req_id] = data;
    state.kanban[req.req_id] = "refined";
    setEditValue(req.req_id, "refined", data.refined_requirement);
    renderCollaboration();
    saveWorkspace();
    toast("已生成补全需求");
  } catch (error) {
    toast(error.message || "需求补全失败");
  } finally {
    els.refineStatus.textContent = "PM 回答后生成";
  }
}

function renderReqevalPanel() {
  if (!els.reqevalPanel) return;
  const req = selectedRequirement();
  const result = req.req_id ? state.reqevaluations?.[req.req_id] : null;
  const profile = result?.model_profile || state.result?.reqeval_profile || {};
  if (els.reqevalModeBadge) {
    els.reqevalModeBadge.textContent = reqevalProfileLabel(profile.current_mode);
  }
  if (els.reqevalBtn) {
    els.reqevalBtn.disabled = state.reqevalLoading || !req.req_id;
    els.reqevalBtn.textContent = state.reqevalLoading ? "评估中..." : "评估当前需求";
  }
  if (!req.req_id) {
    els.reqevalPanel.classList.add("empty-state");
    els.reqevalPanel.innerHTML = "<p>选择一条需求后点击评估，系统会生成 PM 可直接复核的质量结论。</p>";
    return;
  }
  if (!result) {
    const audit = selectedAudit();
    els.reqevalPanel.classList.add("empty-state");
    els.reqevalPanel.innerHTML = `
      <div class="reqeval-empty">
        <b>${escapeHtml(req.req_id)} · ${escapeHtml(req.module || "通用模块")}</b>
        <p>${escapeHtml(req.content || "")}</p>
        <div class="tag-row">
          <span class="tag">当前规则评分 ${escapeHtml(String(audit.audit_score ?? "-"))}</span>
          <span class="tag">${escapeHtml(audit.risk_level || "低")}风险</span>
        </div>
      </div>
    `;
    return;
  }

  const issues = result.issues || [];
  const scoreTone = reqevalScoreTone(result.quality_score);
  els.reqevalPanel.classList.remove("empty-state");
  els.reqevalPanel.innerHTML = `
    <div class="reqeval-result-grid">
      <section class="reqeval-score-card ${scoreTone}">
        <span>需求质量分</span>
        <b>${escapeHtml(result.quality_score ?? "-")}</b>
        <p>${escapeHtml(result.risk_level || "低")}风险 · ${escapeHtml(reqevalModeLabel(result.mode))}</p>
      </section>
      <section class="reqeval-summary-card">
        <span>评估对象</span>
        <b>${escapeHtml(result.req_id || req.req_id)} · ${escapeHtml(result.module || req.module || "通用模块")}</b>
        <p>${escapeHtml(result.requirement || req.content || "")}</p>
      </section>
    </div>
    <div class="reqeval-sections">
      ${reqevalList("主要问题", issues.map((item) => `
        <article class="reqeval-issue ${reqevalSeverityClass(item.severity)}">
          <div class="item-top">
            <b>${escapeHtml(item.type || "范围边界不清")}</b>
            <span>${escapeHtml(reqevalSeverityLabel(item.severity))}</span>
          </div>
          <p>${escapeHtml(item.description || "")}</p>
        </article>
      `).join("") || "<p>未发现明显问题。</p>")}
      ${reqevalList("缺失信息", (result.missing_information || []).map((item) => `<li>${escapeHtml(item)}</li>`).join(""))}
      ${reqevalList("澄清问题", (result.clarification_questions || []).map((item) => `<li>${escapeHtml(item)}</li>`).join(""))}
      ${reqevalList("验收标准初稿", (result.acceptance_criteria || []).map((item) => `<li>${escapeHtml(item)}</li>`).join(""))}
    </div>
    <section class="reqeval-rewrite">
      <span>改写建议</span>
      <p>${escapeHtml(result.rewrite_suggestion || "请补充角色、触发条件、异常处理和验收指标。")}</p>
    </section>
  `;
}

function reqevalList(title, body) {
  return `
    <section class="reqeval-list-card">
      <h3>${escapeHtml(title)}</h3>
      ${body.includes("<article") || body.includes("<p>") ? body : `<ul>${body || "<li>暂无。</li>"}</ul>`}
    </section>
  `;
}

async function evaluateSelectedRequirement() {
  const req = selectedRequirement();
  if (!req.req_id) {
    toast("请先选择一条需求");
    return;
  }
  state.reqevalLoading = true;
  renderReqevalPanel();
  try {
    const project = currentProject();
    const projectContext = [
      project?.name ? `项目名称：${project.name}` : "",
      project?.description ? `项目说明：${project.description}` : "",
      "案例背景：智考云在线考试系统，重点关注登录认证、考试安排、在线答题、防作弊、成绩发布、权限管理和日志审计。",
    ].filter(Boolean).join("\n");
    const res = await fetch("/api/reqeval/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        requirement: req,
        project_context: projectContext,
        contexts: state.result?.contexts?.[req.req_id] || [],
        use_llm: DEFAULT_USE_LLM,
      }),
    });
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || "需求质量评估失败");
    state.reqevaluations[req.req_id] = data;
    if (state.result) {
      state.result.reqeval_results = state.reqevaluations;
    }
    renderReqevalPanel();
    saveWorkspace();
    saveProjectSnapshot();
    toast("已生成需求质量评估结论");
  } catch (error) {
    toast(error.message || "需求质量评估失败");
  } finally {
    state.reqevalLoading = false;
    renderReqevalPanel();
  }
}

function reqevalModeLabel(mode) {
  return {
    "generic-llm": "智能评审",
    "rule-fallback": "规则评审",
    heuristic: "规则评审",
  }[mode] || "质量评审";
}

function reqevalProfileLabel(mode) {
  const value = String(mode || "");
  if (!value) return "评审助手就绪";
  if (value.includes("微调")) return "组织评审规范";
  if (value.includes("模型") || value.includes("LLM") || value.includes("Qwen")) return "智能评审助手";
  if (value.includes("规则")) return "规则评审助手";
  return sanitizePmCopy(value) || "评审助手就绪";
}

function reqevalSeverityLabel(value) {
  return {
    low: "低",
    medium: "中",
    high: "高",
    critical: "关键",
  }[String(value || "").toLowerCase()] || value || "中";
}

function reqevalSeverityClass(value) {
  const severity = String(value || "").toLowerCase();
  if (severity === "critical") return "critical";
  if (severity === "high") return "high";
  if (severity === "medium") return "medium";
  return "low";
}

function reqevalScoreTone(score) {
  const value = Number(score || 0);
  if (value >= 85) return "good";
  if (value >= 70) return "warn";
  return "bad";
}

function renderEditableCenter() {
  const req = selectedRequirement();
  if (!req.req_id) {
    els.editableCenter.classList.add("empty-state");
    els.editableCenter.innerHTML = "<p>分析完成并选择需求后，可编辑验收标准、测试用例、任务拆解、风险建议和补全需求。</p>";
    return;
  }
  const drafts = artifactDrafts(req.req_id);
  const activeDraft = drafts.find((item) => item.key === state.artifactTab) || drafts[0];
  if (!activeDraft) return;
  const edit = editRecord(req.req_id, activeDraft.key, activeDraft.text);
  els.editableCenter.classList.remove("empty-state");
  els.editableCenter.innerHTML = `
    <div class="editable-toolbar">
      ${drafts.map((item) => `
        <button class="artifact-tab ${item.key === activeDraft.key ? "active" : ""}" data-artifact="${item.key}" type="button">${escapeHtml(item.label)}</button>
      `).join("")}
      <span class="edit-status ${edit.status}">${editStatusLabel(edit.status)}</span>
    </div>
    <div class="editable-split">
      <section>
        <h3>系统初稿</h3>
        <pre>${escapeHtml(activeDraft.text || "暂无系统初稿")}</pre>
      </section>
      <section>
        <h3>PM 修订版</h3>
        <textarea id="pmEditText" class="pm-editor">${escapeHtml(edit.text || activeDraft.text || "")}</textarea>
      </section>
    </div>
  `;
  els.editableCenter.querySelectorAll("[data-artifact]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.artifactTab = btn.dataset.artifact;
      renderEditableCenter();
      saveWorkspace();
    });
  });
}

function artifactDrafts(reqId) {
  const req = (state.result?.requirements || []).find((item) => item.req_id === reqId) || selectedRequirement();
  const audit = auditByReq()[reqId] || selectedAudit();
  const acText = (state.result?.acceptance_criteria || [])
    .filter((ac) => ac.req_id === reqId)
    .map((ac) => `${ac.ac_id}\nGiven ${ac.given}\nWhen ${ac.when}\nThen ${ac.then}`)
    .join("\n\n");
  const caseText = (state.result?.test_cases || [])
    .filter((tc) => tc.req_id === reqId)
    .map((tc) => `${tc.case_id} ${tc.title}\n前置：${tc.precondition}\n步骤：${tc.steps}\n期望：${tc.expected_result}`)
    .join("\n\n");
  const taskText = (state.result?.task_breakdown || []).filter((task) => task.req_id === reqId).map((task) => `${task.owner_role} · ${task.estimated_hours}h · ${task.title}`).join("\n");
  const risk = (state.result?.risk_matrix?.items || []).find((item) => item.req_id === reqId);
  const riskText = risk ? `${risk.severity}风险：${risk.reason}\n缓解措施：${risk.mitigation}` : (audit.suggestion || "按常规评审推进。");
  const refinedText = state.refined[reqId]?.refined_requirement || req.content || "";
  const docText = (state.result?.document_sections || []).map((item) => `【${item.section}】${item.content}`).join("\n");
  return [
    { key: "gwt", label: "验收标准", text: acText },
    { key: "cases", label: "测试用例", text: caseText },
    { key: "tasks", label: "任务", text: taskText },
    { key: "risk", label: "风险", text: riskText },
    { key: "refined", label: "补全需求", text: refinedText },
    { key: "docs", label: "报告素材", text: docText },
  ];
}

function adoptAiDraft() {
  const req = selectedRequirement();
  if (!req.req_id) return;
  const draft = artifactDrafts(req.req_id).find((item) => item.key === state.artifactTab) || artifactDrafts(req.req_id)[0];
  setEditValue(req.req_id, draft.key, draft.text, "draft");
  renderEditableCenter();
  saveWorkspace();
  toast("已采纳系统初稿");
}

function saveCurrentEdit() {
  const req = selectedRequirement();
  if (!req.req_id) return;
  const text = document.querySelector("#pmEditText")?.value || "";
  const draft = artifactDrafts(req.req_id).find((item) => item.key === state.artifactTab) || artifactDrafts(req.req_id)[0];
  setEditValue(req.req_id, draft.key, text, "edited");
  renderEditableCenter();
  saveWorkspace();
  saveProjectSnapshot();
  toast("PM 修订已保存");
}

function confirmCurrentEdit() {
  const req = selectedRequirement();
  if (!req.req_id) return;
  const text = document.querySelector("#pmEditText")?.value || "";
  const draft = artifactDrafts(req.req_id).find((item) => item.key === state.artifactTab) || artifactDrafts(req.req_id)[0];
  setEditValue(req.req_id, draft.key, text, "confirmed");
  state.kanban[req.req_id] = "confirmed";
  renderCollaboration();
  saveWorkspace();
  saveProjectSnapshot();
  toast("已标记为 PM 确认版");
}

function renderSelected() {
  if (!state.result || !state.selectedReqId) {
    if (els.ragGraph) {
      els.ragGraph.classList.add("empty-state");
      els.ragGraph.innerHTML = "<p>选择并分析需求后显示证据节点。</p>";
    }
    if (els.auditCompare) {
      els.auditCompare.innerHTML = "";
    }
    if (els.outputPanel) {
      els.outputPanel.classList.add("empty-state");
      els.outputPanel.innerHTML = "<p>分析完成后显示所选需求的产物。</p>";
    }
    return;
  }
  renderRagGraph();
  renderAuditCompare();
  renderOutput();
}

function renderRagGraph() {
  const req = selectedRequirement();
  const contexts = state.result?.contexts?.[state.selectedReqId] || [];
  const acs = selectedAcs();
  const cases = selectedCases();
  const review = (state.result?.review_queue || []).find((item) => item.req_id === state.selectedReqId);
  const topEvidence = contexts.slice(0, 4);
  const evidenceIds = new Set();
  acs.forEach((ac) => splitEvidence(ac.evidence_ids).forEach((id) => evidenceIds.add(id)));
  els.ragGraph.classList.remove("empty-state");
  els.ragGraph.innerHTML = `
    <div class="evidence-brief-grid">
      <article>
        <span>判断依据</span>
        <b>${escapeHtml(String(topEvidence.length))} 条</b>
        <p>用于解释需求风险、验收口径和回归范围。</p>
      </article>
      <article>
        <span>PM 优先级</span>
        <b>${escapeHtml(review?.priority || "P2")}</b>
        <p>${escapeHtml(review?.suggested_action || "按常规评审推进。")}</p>
      </article>
      <article>
        <span>交付覆盖</span>
        <b>${escapeHtml(String(acs.length))} 条验收</b>
        <p>${escapeHtml(`${cases.length} 条检查项，引用 ${evidenceIds.size || 0} 个依据编号。`)}</p>
      </article>
    </div>
    <div class="rag-flow">
      ${ragNode("需求", req.req_id || "-", req.module || "通用模块", req.content || "")}
      ${ragNode("可引用依据", `${topEvidence.length} 条`, "规范与历史经验", topEvidence.map((ctx) => `${ctx.evidence_id}：${ctx.title}`).join("\n") || "暂无证据")}
      ${ragNode("PM 影响", review?.priority || "P2", review?.issue_type || "常规跟踪", review?.suggested_action || "按常规评审推进")}
      ${ragNode("交付判断", `${acs.length} 验收 / ${cases.length} 检查`, "可追溯输出", `引用依据：${Array.from(evidenceIds).join("、") || "待生成"}`)}
    </div>
    <div class="evidence-grid">
      ${topEvidence.map((ctx) => evidenceCard(ctx)).join("") || "<p>暂无决策依据。</p>"}
    </div>
  `;
}

function ragNode(label, main, sub, tooltip) {
  return `
    <div class="rag-node">
      <small>${escapeHtml(label)}</small>
      <b>${escapeHtml(main)}</b>
      <span>${escapeHtml(sub)}</span>
      <div class="tooltip"><p>${escapeHtml(tooltip).replaceAll("\n", "<br>")}</p></div>
    </div>
  `;
}

function evidenceCard(ctx) {
  return `
    <article class="evidence-card ${categoryToClass(ctx.category)}">
      <div class="item-top">
        <b>${escapeHtml(ctx.evidence_id || "")}</b>
        <span>${escapeHtml(categoryLabel(ctx.category))}</span>
      </div>
      <p>${escapeHtml(ctx.title || "")}</p>
      <div class="score-line"><i style="width:${scorePercent(ctx.score)}%"></i></div>
      <div class="item-meta">
        <span>score=${escapeHtml(ctx.score || "0")}</span>
      </div>
      <div class="tooltip">
        <strong>${escapeHtml(ctx.match_reason || "语义相似召回")}</strong>
        <p>${escapeHtml(ctx.excerpt || ctx.content || "")}</p>
      </div>
    </article>
  `;
}

function renderAuditCompare() {
  const req = selectedRequirement();
  const audit = selectedAudit();
  const issues = normalizedIssues(audit);
  const refined = state.refined[req.req_id]?.refined_requirement;
  els.auditCompare.innerHTML = `
    <div class="compare-card">
      <span>原始需求</span>
      <p>${escapeHtml(req.content || "")}</p>
      <div class="tag-row">
        ${(issues.length ? issues : ["未发现明显问题"]).map((issue) => `<span class="tag">${escapeHtml(issue)}</span>`).join("")}
      </div>
    </div>
    <div class="compare-card improved">
      <span>${refined ? "补全后的需求" : "PM 处理建议"}</span>
      <p>${escapeHtml(refined || audit.suggestion || "需求描述较清晰，可进入验收标准设计。")}</p>
      <div class="tag-row">
        <span class="tag">质量 ${escapeHtml(String(audit.audit_score ?? "-"))}</span>
        <span class="tag">${escapeHtml(audit.risk_level || "低")}风险</span>
      </div>
    </div>
  `;
}

function renderOutput() {
  if (!state.result || !state.selectedReqId) return;
  if (state.activeTab === "gwt") renderGwt();
  if (state.activeTab === "cases") renderCases();
  if (state.activeTab === "trace") renderTrace();
}

function renderGwt() {
  const acs = selectedAcs();
  els.outputPanel.classList.remove("empty-state");
  els.outputPanel.innerHTML = acs.map((ac) => `
    <article class="output-card">
      <div class="item-top">
        <h3>${escapeHtml(ac.ac_id || "AC")}</h3>
        <span>${escapeHtml(ac.type || "场景")}</span>
      </div>
      <dl>
        <dt>前置条件</dt><dd>${escapeHtml(ac.given || "")}</dd>
        <dt>触发动作</dt><dd>${escapeHtml(ac.when || "")}</dd>
        <dt>验收结果</dt><dd>${escapeHtml(ac.then || "")}</dd>
      </dl>
      <div class="tag-row">${splitEvidence(ac.evidence_ids).map((id) => `<span class="tag">${escapeHtml(id)}</span>`).join("")}</div>
    </article>
  `).join("") || "<p>暂无验收标准。</p>";
}

function renderCases() {
  const cases = selectedCases();
  els.outputPanel.classList.remove("empty-state");
  els.outputPanel.innerHTML = cases.map((tc) => `
    <article class="output-card">
      <div class="item-top">
        <h3>${escapeHtml(tc.case_id || "TC")}</h3>
        <span>${escapeHtml(tc.priority || "中")}</span>
      </div>
      <dl>
        <dt>标题</dt><dd>${escapeHtml(tc.title || "")}</dd>
        <dt>来源验收标准</dt><dd>${escapeHtml(tc.source_ac_id || "-")}</dd>
        <dt>前置条件</dt><dd>${escapeHtml(tc.precondition || "")}</dd>
        <dt>测试步骤</dt><dd>${escapeHtml(tc.steps || "").replaceAll("\n", "<br>")}</dd>
        <dt>预期结果</dt><dd>${escapeHtml(tc.expected_result || "")}</dd>
      </dl>
      <div class="tag-row">${splitEvidence(tc.evidence_ids).map((id) => `<span class="tag">${escapeHtml(id)}</span>`).join("")}</div>
    </article>
  `).join("") || "<p>暂无测试用例。</p>";
}

function renderTrace() {
  const rows = (state.result?.traceability || []).filter((row) => String(row["需求编号"] || row.req_id || "") === state.selectedReqId);
  els.outputPanel.classList.remove("empty-state");
  els.outputPanel.innerHTML = rows.map((row) => `
    <article class="output-card trace-card">
      <div class="item-top">
        <h3>${escapeHtml(row["需求编号"] || row.req_id || "")} 追溯链</h3>
        <span>${escapeHtml(row["覆盖状态"] || "")}</span>
      </div>
      <dl>
        <dt>主要问题</dt><dd>${escapeHtml(row["主要问题"] || "")}</dd>
        <dt>依据编号</dt><dd>${escapeHtml(row["RAG证据ID"] || row["依据编号"] || "")}</dd>
        <dt>验收标准</dt><dd>${escapeHtml(row["验收标准ID"] || "")}</dd>
        <dt>测试用例</dt><dd>${escapeHtml(row["测试用例ID"] || "")}</dd>
      </dl>
    </article>
  `).join("") || "<p>暂无追溯信息。</p>";
}

function syncModeUi() {
  els.modeBtns?.forEach((btn) => btn.classList.toggle("active", btn.dataset.mode === state.mode));
  els.compareControls?.classList.toggle("hidden", state.mode !== "compare");
  applyActiveView();
}

function initializeKanban() {
  (state.result?.requirements || []).forEach((req) => {
    if (!state.kanban[req.req_id]) {
      const needsClarify = (state.result?.clarification_questions || []).some((item) => item.req_id === req.req_id);
      state.kanban[req.req_id] = needsClarify ? "clarify" : "review";
    }
  });
}

function initializePmEdits() {
  (state.result?.requirements || []).forEach((req) => {
    artifactDrafts(req.req_id).forEach((draft) => editRecord(req.req_id, draft.key, draft.text));
  });
}

function moveKanban(reqId, direction) {
  const current = kanbanStatus(reqId);
  const index = KANBAN_STATUSES.findIndex((item) => item.key === current);
  const nextIndex = direction === "next" ? Math.min(index + 1, KANBAN_STATUSES.length - 1) : Math.max(index - 1, 0);
  state.kanban[reqId] = KANBAN_STATUSES[nextIndex].key;
  state.selectedReqId = reqId;
  renderAll();
  saveWorkspace();
  saveProjectSnapshot();
}

function kanbanStatus(reqId) {
  return state.kanban[reqId] || "review";
}

function editRecord(reqId, key, fallback = "") {
  if (!state.pmEdits[reqId]) state.pmEdits[reqId] = {};
  if (!state.pmEdits[reqId][key]) {
    state.pmEdits[reqId][key] = { text: sanitizePmCopy(fallback || ""), status: "draft", updated_at: "" };
  } else {
    state.pmEdits[reqId][key].text = sanitizePmCopy(state.pmEdits[reqId][key].text || "");
  }
  return state.pmEdits[reqId][key];
}

function setEditValue(reqId, key, text, status = "edited") {
  if (!state.pmEdits[reqId]) state.pmEdits[reqId] = {};
  state.pmEdits[reqId][key] = {
    text: sanitizePmCopy(text),
    status,
    updated_at: new Date().toLocaleString("zh-CN"),
  };
}

function enhanceMarkdownReport() {
  const parts = [state.markdownReport || "# PM 项目管理分析报告\n"];
  const project = state.projects.find((item) => Number(item.project_id) === Number(state.currentProjectId));
  if (project) {
    parts.push("\n\n## 项目档案\n");
    parts.push(markdownTable([{
      project_id: project.project_id,
      name: project.name,
      status: project.status,
      last_analyzed_at: project.last_analyzed_at || "",
    }]));
  }
  const compare = state.compareResult?.version_compare;
  if (compare) {
    parts.push("\n\n## 需求版本变更分析\n");
    parts.push(markdownTable(compare.change_impact_summary || []));
    parts.push("\n\n### 相似历史变更案例\n");
    parts.push(markdownTable(compare.similar_change_cases || []));
  }
  if (state.result?.historical_evidence?.length) {
    parts.push("\n\n## 历史知识库检索证据\n");
    parts.push(markdownTable(state.result.historical_evidence));
  }
  const assignments = state.result?.assignment_recommendations?.recommendations || [];
  if (assignments.length) {
    parts.push("\n\n## 智能派工与 PM 确认记录\n");
    parts.push(markdownTable(assignments.map((item) => ({
      task_id: item.task_id,
      title: item.title,
      ai_recommended_owner: item.recommended_owner,
      score: item.recommendation_score,
      pm_owner: item.pm_assignment?.name || item.pm_assignment?.owner_name || item.recommended_owner,
      pm_hours: item.pm_assignment?.estimated_hours || item.estimated_hours,
      status: assignmentStatusLabel(item.pm_assignment?.status),
      note: item.pm_assignment?.note || "",
    }))));
  }
  if (state.qualityRuns?.length) {
    parts.push("\n\n## 质量验收记录\n");
    parts.push(markdownTable(state.qualityRuns.map((run) => ({
      run_id: run.run_id,
      test_type: run.test_type,
      status: qualityStatusLabel(run.status),
      started_at: run.started_at,
      duration_seconds: run.duration_seconds,
      screenshot: run.screenshot_path || "",
      error_message: run.error_message || "",
    }))));
  }
  if (state.result?.requirements?.length) {
    parts.push("\n\n## 评审闭环 Kanban 状态\n");
    parts.push(markdownTable(state.result.requirements.map((req) => ({
      req_id: req.req_id,
      module: req.module,
      status: statusLabel(kanbanStatus(req.req_id)),
      content: req.content,
    }))));
  }
  const editRows = [];
  Object.entries(state.pmEdits).forEach(([reqId, artifacts]) => {
    Object.entries(artifacts).forEach(([artifact, edit]) => {
      if (edit.status !== "draft" || edit.text) {
        editRows.push({
          req_id: reqId,
          artifact,
          status: editStatusLabel(edit.status),
          updated_at: edit.updated_at || "",
          pm_version: edit.text || "",
        });
      }
    });
  });
  if (editRows.length) {
    parts.push("\n\n## 系统初稿与 PM 确认版\n");
    parts.push(markdownTable(editRows));
  }
  const refinedRows = Object.values(state.refined);
  if (refinedRows.length) {
    parts.push("\n\n## 澄清问题处理记录\n");
    parts.push(markdownTable(refinedRows));
  }
  return parts.join("\n");
}

function downloadMarkdown() {
  if (!state.result) return;
  const blob = new Blob([enhanceMarkdownReport()], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "pm-pilot-report.md";
  link.click();
  URL.revokeObjectURL(url);
}

function markdownTable(rows) {
  if (!rows.length) return "暂无数据";
  const keys = Object.keys(rows[0]);
  const header = `| ${keys.join(" | ")} |`;
  const sep = `| ${keys.map(() => "---").join(" | ")} |`;
  const body = rows.map((row) => `| ${keys.map((key) => mdCell(row[key])).join(" | ")} |`);
  return [header, sep, ...body].join("\n");
}

function mdCell(value) {
  return String(value ?? "").replaceAll("\n", " ").replaceAll("|", "/");
}

function setLoading(loading) {
  els.main.classList.toggle("loading", loading);
  els.analyzeBtn.disabled = loading;
}

function setCompareLoading(loading) {
  els.compareBtn.disabled = loading;
  els.compareBtn.textContent = loading ? "分析中..." : "开始变更影响分析";
}

function selectedRequirement() {
  return (state.result?.requirements || []).find((req) => req.req_id === state.selectedReqId) || {};
}

function selectedAudit() {
  return auditByReq()[state.selectedReqId] || {};
}

function selectedAcs() {
  return (state.result?.acceptance_criteria || []).filter((ac) => ac.req_id === state.selectedReqId);
}

function selectedCases() {
  return (state.result?.test_cases || []).filter((tc) => tc.req_id === state.selectedReqId);
}

function auditByReq() {
  return Object.fromEntries((state.result?.audits || []).map((audit) => [audit.req_id, audit]));
}

function prioritizeBySelected(items) {
  return [...items].sort((left, right) => {
    const leftScore = left.req_id === state.selectedReqId ? 0 : 1;
    const rightScore = right.req_id === state.selectedReqId ? 0 : 1;
    return leftScore - rightScore;
  });
}

function normalizedIssues(audit) {
  return (audit.issues || []).filter((issue) => issue && issue !== "未发现明显问题");
}

function cellSeverity(items) {
  if (!items.length) return "empty";
  if (items.some((item) => item.severity === "高")) return "high";
  if (items.some((item) => item.severity === "中")) return "mid";
  return "low";
}

function riskToClass(risk) {
  if (risk === "高") return "high";
  if (risk === "中") return "mid";
  return "low";
}

function priorityClass(priority) {
  if (priority === "P0") return "p0";
  if (priority === "P1") return "p1";
  return "p2";
}

function categoryLabel(category) {
  if (category === "quality_guidelines") return "质量规范";
  if (category === "test_case_templates") return "测试模板";
  if (category === "history_examples") return "历史案例";
  if (category === "historical_case") return "历史知识库";
  return category || "知识片段";
}

function categoryToClass(category) {
  if (category === "quality_guidelines") return "quality";
  if (category === "test_case_templates") return "template";
  if (category === "history_examples") return "history";
  if (category === "historical_case") return "history";
  return "";
}

function scorePercent(score) {
  const value = Number.parseFloat(score);
  if (Number.isNaN(value)) return 10;
  return Math.max(8, Math.min(100, Math.round(value * 100)));
}

function splitEvidence(value) {
  return String(value || "")
    .replaceAll(",", "、")
    .split("、")
    .map((item) => item.trim())
    .filter(Boolean);
}

function highlightVagueWords(text) {
  const words = ["快速", "稳定", "高效", "友好", "美观", "尽可能", "实时", "及时", "大量", "简单", "方便", "可靠", "良好"];
  let html = text;
  words.forEach((word) => {
    html = html.replaceAll(word, `<mark>${word}</mark>`);
  });
  return html;
}

function statusLabel(key) {
  return KANBAN_STATUSES.find((item) => item.key === key)?.label || key;
}

function editStatusLabel(status) {
  return { draft: "系统草稿", edited: "PM 已修改", confirmed: "PM 已确认" }[status] || status;
}

function assignmentStatusLabel(status) {
  return {
    ai_recommended: "系统推荐",
    edited: "PM 已修改",
    confirmed: "PM 已确认",
  }[status] || status || "系统推荐";
}

function loadWorkspace() {
  try {
    const cached = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    state.kanban = cached.kanban || {};
    state.pmEdits = cached.pmEdits || {};
    state.refined = cached.refined || {};
    state.reqevaluations = cached.reqevaluations || {};
    state.mode = cached.mode || "single";
    state.activeView = cached.activeView || "overview";
    state.activeTab = cached.activeTab || "gwt";
    state.artifactTab = cached.artifactTab || state.activeTab || "gwt";
    state.inputDrawerOpen = cached.inputDrawerOpen ?? true;
    state.qualityTab = cached.qualityTab || "report";
  } catch {
    state.kanban = {};
    state.pmEdits = {};
    state.refined = {};
    state.reqevaluations = {};
  }
}

function saveWorkspace() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify({
    kanban: state.kanban,
    pmEdits: state.pmEdits,
    refined: state.refined,
    reqevaluations: state.reqevaluations,
    mode: state.mode,
    activeView: state.activeView,
    activeTab: state.activeTab,
    artifactTab: state.artifactTab,
    inputDrawerOpen: state.inputDrawerOpen,
    qualityTab: state.qualityTab,
  }));
}

async function saveProjectSnapshot() {
  if (!state.currentProjectId) return;
  try {
    await fetch(`/api/projects/${state.currentProjectId}/snapshot`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prd_text: els.prdInput?.value || "",
        analysis: state.result,
        compare: state.compareResult,
        kanban: state.kanban,
        pm_edits: state.pmEdits,
      }),
    });
  } catch {
    // LocalStorage still keeps the demo usable if persistence temporarily fails.
  }
}

function toast(message) {
  els.toast.textContent = message;
  els.toast.classList.add("show");
  setTimeout(() => els.toast.classList.remove("show"), 2600);
}

function sanitizePmCopy(value) {
  return String(value ?? "")
    .replaceAll("RA-RAG", "证据增强")
    .replaceAll("RAG 检索增强", "知识库证据增强")
    .replaceAll("RAG检索增强", "知识库证据增强")
    .replaceAll("RAG 证据检索", "知识库证据检索")
    .replaceAll("RAG证据检索", "知识库证据检索")
    .replaceAll("RAG 证据约束", "知识库证据约束")
    .replaceAll("RAG证据约束", "知识库证据约束")
    .replaceAll("RAG 证据", "知识库证据")
    .replaceAll("RAG证据", "知识库证据")
    .replaceAll("RAG", "知识库证据")
    .replaceAll("GWT 验收标准", "验收标准")
    .replaceAll("GWT、", "验收标准、")
    .replaceAll("GWT /", "验收标准 /")
    .replaceAll("GWT", "验收标准")
    .replaceAll("E2E", "完整流程验收")
    .replaceAll("Playwright", "验收脚本")
    .replaceAll("API测试", "接口验收")
    .replaceAll("API 测试", "接口验收")
    .replaceAll("LLM 生成", "智能生成")
    .replaceAll("LLM", "智能生成服务")
    .replaceAll("Qwen", "智能生成服务")
    .replaceAll("AI 项目管理", "智能项目管理")
    .replaceAll("AI项目管理", "智能项目管理")
    .replaceAll("AI 原稿", "系统初稿")
    .replaceAll("AI原稿", "系统初稿")
    .replaceAll("AI 初稿", "系统初稿")
    .replaceAll("AI初稿", "系统初稿")
    .replaceAll("AI 服务", "智能生成服务")
    .replaceAll("自动化资产", "复用资料")
    .replaceAll("自动化测试", "回归验收")
    .replaceAll("接口测试", "接口验收")
    .replaceAll("端到端", "完整流程")
    .replaceAll("运行模式", "工作方式");
}

function escapeHtml(value) {
  return sanitizePmCopy(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

window.raRagPmWorkspace = {
  exportMarkdown: enhanceMarkdownReport,
  snapshot: () => ({
    hasAnalysis: Boolean(state.result),
    hasCompare: Boolean(state.compareResult),
    selectedReqId: state.selectedReqId,
    kanban: state.kanban,
    pmEdits: state.pmEdits,
    refined: state.refined,
  }),
};
