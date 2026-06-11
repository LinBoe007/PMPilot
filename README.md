# PMPilot

PMPilot 是一个面向项目经理的智能项目管理工作台，中文名为“项目经理智能副驾”。它把 PRD 中的自然语言需求转化为可评审、可修订、可追踪、可交付的项目管理资产，覆盖需求质量评审、范围控制、计划排期、资源派工、质量验收、变更影响分析和组织过程资产沉淀。

内置案例项目为“智考云在线考试系统”。该案例用于演示从需求文档到 PM 行动清单、验收标准、测试用例、风险矩阵和项目报告素材的完整管理流程。

![PMPilot dashboard](report_assets/demo_dashboard.png)

## 功能特性

- PM 行动中心：聚合项目健康度、待评审需求、范围风险、资源负载和交付关注点。
- 需求质量评审：识别模糊表述、不可验收、缺少异常流程、权限边界不清等问题。
- 单条需求评估：输出质量分、问题类型、缺失信息、澄清问题、验收标准初稿和改写建议。
- 范围与计划管理：生成需求清单、WBS、甘特图、工时估算、风险矩阵和沟通计划。
- 团队资源派工：结合成员技能、周容量、当前负载和历史表现推荐负责人，支持 PM 修订确认。
- 质量验收中心：汇总验收准备、阻塞项、验收结论、截图证据和复验动作。
- 变更影响分析：对比旧版/新版 PRD，输出新增、删除、修改需求、返工工时和审批建议。
- 历史依据沉淀：复用质量规范、测试模板、历史案例和风险经验，为评审结论提供依据。
- PM 可编辑交付物：系统生成初稿，PM 修订确认后再作为最终交付内容。

## 技术栈

- 后端：Python、Starlette、Uvicorn、SQLite
- 前端：原生 HTML / CSS / JavaScript
- 文档与报告：Markdown、PyMuPDF、python-docx、openpyxl
- 可选智能生成服务：DashScope 兼容接口

项目不配置外部生成服务也可以运行。本地规则模式已覆盖主要演示流程，适合教学、答辩和轻量部署。

## 快速启动

### Windows PowerShell

```powershell
.\install.ps1
.\start.ps1
```

启动后访问：

```text
http://localhost:8601
```

首次打开后，可点击页面中的“初始化”生成智考云案例项目和历史知识库。

### 手动启动

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn impact_app:app --host 127.0.0.1 --port 8601
```

### Docker Compose

```powershell
docker compose up --build
```

## 可选环境变量

复制示例配置：

```powershell
Copy-Item .env.example .env
```

`.env` 仅用于本地运行，不要提交到 GitHub。

```text
DASHSCOPE_API_KEY=your_qwen_api_key_here
QWEN_MODEL=qwen-plus
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
REQEVAL_TARGET_MODEL=ReqEval-Qwen
```

## 目录结构

```text
.
├── impact_app.py              # 主后端服务入口
├── impact_ui/                 # PM 工作台前端
├── src/                       # 需求分析、PM 分析、质量评估、派工和存储服务
├── data/
│   ├── knowledge/             # 质量规范、测试模板、历史案例知识库
│   └── samples/               # 示例 PRD
├── tools/                     # 截图采集和报告生成脚本
├── report_assets/             # README 和报告可复用截图
├── legacy/                    # 早期 Streamlit 原型，仅作历史参考
├── install.ps1                # 安装依赖
├── start.ps1                  # 启动工作台
└── 部署指南.md                # 换机部署说明
```

## 开源安全说明

以下文件是本地运行产物，已通过 `.gitignore` 排除：

- `.env`
- `.venv/`
- `data/app.db`
- `uvicorn_*.log`
- `__pycache__/`
- `tmp/`

提交前建议执行：

```powershell
git status --ignored
```

确认真实密钥、数据库和本地日志没有进入暂存区。

## 团队成员

林博逸、杨念念、厉仁杰

## License

MIT License
