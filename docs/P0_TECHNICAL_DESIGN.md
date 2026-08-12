# YYAbroad P0 技术方案

## 1. 方案目标

本方案用于指导 YYAbroad P0 内部原型的开发。

P0 需要跑通以下核心链路：

> 建立学生画像 → 搜索并核验项目 → 生成选校清单 → 规划 CV/PS 材料 → 生成申请任务

P0 是单用户、受控环境中的在线 Web App，不实现注册登录，不公开保存大量真实学生数据。

## 2. P0 技术原则

- 先做单体架构，不拆微服务。
- 后端保持一个 FastAPI 服务和一个 PostgreSQL，把复杂度放在 Agent 能力层，而不是基础设施层。
- P0 使用一个主 Agent 和可控的 Agent Harness；多 Agent 只预留接口，不作为核心依赖。
- 大模型负责理解、抽取和解释，业务状态必须写入数据库。
- 大模型提出计划和工具调用，程序负责权限、循环上限、停止条件、重试和状态落库。
- 官网事实必须保存来源，不能只保存模型生成的结论。
- 记忆只保存经过确认或可追溯的信息，不能把模型猜测写成学生事实。
- 所有工具只读或修改 YYAbroad 内部数据，不执行外部提交和付款。
- 为 P1 多用户模式预留 `owner_id`，但 P0 固定为 `local-admin`。
- 模型、存储和搜索服务通过接口封装，避免业务代码绑定单一供应商。

## 3. 总体架构

```mermaid
flowchart LR
    U["浏览器"] --> W["Next.js Web App"]
    W -->|"REST / SSE"| A["FastAPI Backend"]
    A --> H["Agent Harness"]
    H --> Ctx["Context Builder"]
    H --> Plan["Planner / Replanner"]
    H --> Loop["Loop Controller"]
    H --> Mem["Memory Manager"]
    H --> Reg["Skills + Tool / MCP Registry"]
    H --> Safe["Guardrails + Human Approval"]
    H --> Obs["Tracing + Evals"]
    H --> L["LLM Provider"]
    Reg --> T["P0 Tools"]
    Reg --> MCP["MCP Client / Adapter"]
    T --> C["官网抓取与解析"]
    T --> D["文档解析"]
    T --> P["选校与材料规则"]
    A --> DB["PostgreSQL"]
    A --> FS["本地文件存储"]
```

P0 部署为三个容器：

1. `web`：Next.js 前端。
2. `api`：FastAPI、Agent 和工具。
3. `db`：PostgreSQL。

Agent Harness 只是 `api` 容器中的一组 Python 模块，不是第四个服务。这样可以具备完整的规划、记忆、工具和评测能力，同时维持低运维成本。

## 4. 技术栈

| 层级 | 技术选择 | P0 用途 |
|---|---|---|
| 前端 | Next.js App Router、React、TypeScript | 页面、对话工作台和业务操作 |
| UI | Tailwind CSS、shadcn/ui | 快速搭建统一界面 |
| 前端请求 | TanStack Query | API 缓存、加载和错误状态 |
| 后端 | Python、FastAPI、Pydantic | API、文件处理、Agent 和结构化校验 |
| 对话流式传输 | Server-Sent Events（SSE） | 返回模型文本和工具执行进度 |
| 数据库 | PostgreSQL | 保存画像、项目、来源、材料和任务 |
| ORM 与迁移 | SQLAlchemy 2、Alembic | 数据访问和数据库版本管理 |
| 大模型 | 阿里云百炼 Qwen（默认）＋OpenAI（可选） | 推理、结构化输出和工具调用 |
| 模型协议 | OpenAI Responses / Chat Completions 兼容接口 | 通过 Provider Router 解耦供应商 |
| Agent Harness | 自研轻量 Python Runtime | 统一承载上下文、规划、循环、记忆、工具、审批和追踪 |
| 工具协议 | Function Calling、Structured Outputs | 可靠地产生和校验结构化工具调用 |
| 外部工具协议 | MCP Client / Adapter | 发现并接入标准化外部工具和数据源 |
| Agent Skills | `SKILL.md`＋JSON Schema＋YAML Policy＋Skill Registry | 将画像、选校、CV、PS、项目研究等能力封装为可评测技能 |
| 检索增强 | PostgreSQL 全文检索＋证据片段 | 实现轻量 RAG，不额外部署向量数据库 |
| Agent 可观测性 | 结构化 Trace＋OpenTelemetry 接口 | 记录每一步模型、工具、证据、耗时和成本 |
| PDF 解析 | PyMuPDF | 提取 CV 和成绩单文本 |
| DOCX 解析 | python-docx | 读取 CV、PS 等 Word 文件 |
| 扫描件处理 | PDF 页面渲染＋多模态模型 | 处理图片型成绩单和截图 |
| 官网读取 | HTTPX、Beautiful Soup、Trafilatura | 获取和清洗官网正文 |
| 动态网页兜底 | Playwright Python（后续专项） | 处理必须执行 JavaScript 的官网页面；当前 P0 未启用 |
| 测试 | Pytest、Vitest、Playwright Test | 后端、前端和端到端测试 |
| 工程工具 | `uv`、pnpm、Ruff、ESLint、Prettier | 依赖、格式和质量检查 |
| 本地部署 | Docker Compose | 一条命令启动完整 P0 环境 |

### 4.1 为什么选择 Next.js＋FastAPI

- Next.js 适合构建响应式 Web App、页面路由和交互界面。
- FastAPI 与 Pydantic 适合定义 Agent 工具、结构化输出和文件解析接口。
- Python 更方便复用网页解析、PDF 处理和 AI 相关生态。
- 前后端通过 OpenAPI 保持接口清晰，后续可以独立扩展。

### 4.2 P0 暂不使用的技术

| 暂不使用 | 原因 |
|---|---|
| LangChain / LangGraph Runtime | P0 先用轻量 Harness 实现同类核心抽象，减少框架耦合；保留后续迁移接口 |
| 多 Agent 实际执行 | 增加成本和不确定性；P0 只保留 `delegate()` 接口和 Trace 数据结构 |
| 向量数据库 | P0 只有少量项目和材料，结构化检索已经足够 |
| Redis / 消息队列 | P0 没有持续后台任务，用户触发后直接流式执行 |
| Kubernetes | 三个容器使用 Docker Compose 即可 |
| 原生客户端 | P0 以响应式 Web App 为主 |
| 浏览器插件 | 网申预填属于 P2 |

这里的“不使用”不代表技术方案缺少相应能力：P0 仍实现状态图、可恢复循环、RAG、记忆和规划，只是不为这些概念单独引入重型框架或服务。

## 5. 代码仓库结构

```text
YYAbroad/
├── apps/
│   └── web/                       # Next.js Web App
│       ├── app/
│       │   ├── page.tsx           # 今日工作台 / Agent 首页
│       │   ├── profile/           # 学生画像
│       │   ├── programs/          # 项目搜索与详情
│       │   ├── shortlist/         # 选校清单
│       │   ├── materials/         # CV / PS 材料规划
│       │   └── applications/      # 时间线与任务
│       ├── components/
│       ├── lib/
│       └── tests/
├── services/
│   └── api/                       # FastAPI Backend
│       ├── app/
│       │   ├── api/               # HTTP / SSE 路由
│       │   ├── agent/             # 轻量 Agent Harness
│       │   │   ├── harness.py     # 一次 Agent Run 的总入口
│       │   │   ├── loop.py        # 循环、预算、重试和停止条件
│       │   │   ├── context.py     # Context Engineering
│       │   │   ├── planner.py     # 规划、重规划和状态推进
│       │   │   ├── memory.py      # 工作、语义和情景记忆
│       │   │   ├── skills.py      # Skills 注册、版本和路由
│       │   │   ├── guardrails.py  # 输入、工具和输出保护
│       │   │   ├── tracing.py     # Run / Step / Tool Trace
│       │   │   └── mcp/           # MCP 客户端与工具适配
│       │   ├── tools/             # Agent 可调用工具
│       │   ├── domain/            # 核心业务模型和规则
│       │   ├── models/            # SQLAlchemy 数据模型
│       │   ├── schemas/           # Pydantic 请求与响应
│       │   ├── repositories/      # 数据访问层
│       │   ├── services/          # 项目、材料和任务服务
│       │   ├── integrations/      # LLM、网页和文件解析适配器
│       │   ├── prompts/           # 版本化提示词
│       │   ├── skills/            # 留学业务技能定义与评测样例
│       │   │   ├── applicant-profile/
│       │   │   ├── program-research/
│       │   │   ├── program-compare/
│       │   │   ├── shortlist-builder/
│       │   │   ├── cv-planner/
│       │   │   ├── ps-planner/
│       │   │   └── application-timeline/
│       │   └── main.py
│       ├── alembic/
│       └── tests/
├── data/
│   ├── seed/                      # 跨专业项目目录与项目级官方 URL
│   └── uploads/                   # P0 本地上传文件，不提交 Git
├── infra/
│   └── docker-compose.yml
├── scripts/
│   ├── seed_programs.py
│   ├── verify_program_sources.py
│   └── run_agent_evals.py
├── docs/
│   ├── PRD.md
│   └── P0_TECHNICAL_DESIGN.md
├── .env.example
├── Makefile
└── README.md
```

## 6. P0 Agent 与 AIGC 能力设计

### 6.1 Agent Harness

Agent Harness 是整个 Agent 的运行外壳，负责把模型、上下文、记忆、规划、工具、权限、追踪和评测装进一个可控执行环境。它不是新的后端服务，也不是只写一段系统提示词。

一次 `AgentRun` 统一包含：

- `goal`：本次要完成的用户目标。
- `context_snapshot`：本轮真正交给模型的上下文快照。
- `plan`：步骤、依赖、状态和成功条件。
- `budget`：最大步骤、最大工具调用、Token、时间和费用预算。
- `tool_policy`：当前 Skill 允许使用的工具和权限。
- `trace`：模型、工具、证据、错误、审批和输出记录。
- `checkpoint`：可恢复的执行状态。

P0 自研轻量 Harness，接口保持框架无关。未来可替换为 Agents SDK 或 LangGraph，但业务模型、工具 Schema 和评测集不随框架迁移。

### 6.2 Loop Engineering（循环工程）

P0 的 Agent Loop 采用受控状态机：

```mermaid
flowchart LR
    O["Observe 观察"] --> C["Context 构建上下文"]
    C --> P["Plan 规划"]
    P --> A["Act 调用工具"]
    A --> V["Verify 验证"]
    V --> R["Reflect 反思或纠错"]
    R --> M["Memory 选择性写入记忆"]
    M --> S{"成功、受阻或预算耗尽？"}
    S -->|"否"| C
    S -->|"是"| F["Final 输出"]
```

Loop Engineering 的重点不是让模型无限自主循环，而是工程化控制：

- 每个 Run 默认最多 8 个步骤、12 次工具调用、单工具最多重试 2 次。
- 工具错误区分参数错误、瞬时错误、权限错误和业务无结果。
- 每一步都检查成功条件、重复调用、预算和停止条件。
- 已完成的步骤不得重复执行；事实不足时明确返回“待确认”。
- 修改内部业务数据前做 Schema 和权限校验；外部写操作 P0 一律拒绝。
- Run 可从最近 Checkpoint 恢复，避免页面断开后从头重复抓取。

### 6.3 Context Engineering（上下文工程）

上下文不等于把所有历史消息全部塞给模型。`ContextBuilder` 按当前任务组装最小充分上下文：

1. 系统边界、当前 Skill 和输出 Schema。
2. 当前目标、计划、已完成步骤和剩余预算。
3. 已确认的学生画像、目标和相关经历。
4. 与本轮有关的项目、任务、材料和官方证据。
5. 最近对话摘要，而非无限增长的完整历史。
6. 当前可用工具的精简描述和权限。

上下文项带有 `source`、`updated_at`、`confidence` 和 `token_estimate`。超过预算时优先保留用户目标、硬性约束、最新事实和证据，压缩早期对话与低相关内容。

### 6.4 Memory（记忆系统）

P0 在同一个 PostgreSQL 中实现五类记忆，不引入独立 Memory 服务：

| 记忆类型 | 内容 | 保存位置 | 写入规则 |
|---|---|---|---|
| Working Memory | 当前 Run、计划、工具结果和临时变量 | `agent_runs` / `agent_steps` | Run 内自动写入，完成后可压缩 |
| Semantic Memory | 学生画像、偏好、目标和已确认事实 | 业务表＋`memories` | 用户确认或可靠文档证据后写入 |
| Episodic Memory | 做过的选择、原因、申请事件和失败经历 | `memory_events` | 记录时间、来源和关联对象 |
| Procedural Memory | Skills、提示词、规则和工具使用方法 | 版本化代码文件 | 由开发者发布，不由模型自行修改 |
| Artifact Memory | CV、PS、成绩单、选校方案和来源快照 | `documents` / 对象路径 | 保存版本、哈希和来源关系 |

记忆写入采用 `propose → validate → persist`：模型只能提出候选记忆，程序校验来源、敏感字段和冲突后保存。用户可以查看、修改和删除长期记忆。出现冲突时保留版本，不静默覆盖。

### 6.5 Planning 与 Replanning（规划与重规划）

复杂任务先产生结构化 `Plan`，简单问答可以跳过规划：

```text
Plan
├── goal / success_criteria
├── constraints / assumptions
├── steps[]
│   ├── id / action / dependencies
│   ├── required_tool / expected_output
│   └── status: pending | running | completed | blocked | skipped
└── stop_reason
```

- 计划必须落到可验证步骤，不能只有“分析一下”“继续研究”等空动作。
- 工具无结果、官网字段冲突、硬性条件不满足或用户目标改变时触发 Replanning。
- 只重排未完成步骤，保留已验证成果与证据。
- 选校计划同时包含硬约束检查和软偏好评分，模型不能绕过硬约束。

### 6.6 Tool Use、Function Calling 与 MCP

所有本地工具和 MCP 工具统一映射为 `ToolSpec`：名称、说明、JSON Schema、只读/写入级别、超时、重试、审批策略和返回 Schema。模型只看到当前 Skill 需要的工具，避免工具过多导致误选。

MCP（Model Context Protocol）用于把外部数据和工具以标准协议接入 Agent：

- `MCPClientManager` 负责连接、能力发现、健康检查和会话生命周期。
- `MCPToolAdapter` 把 MCP Tool Schema 转换为 Harness 的 `ToolSpec`。
- 服务器和工具使用白名单；名称冲突通过命名空间解决。
- MCP 返回内容与网页内容一样视为不可信数据，不能覆盖系统指令。
- P0 至少接入一个只读 MCP Server 或提供一个可运行的示例适配器，用于验证工具发现和调用链。
- 邮箱、官网表单和日历等具有外部副作用的 MCP 工具只在 P1/P2 开放，并经过 OAuth、最小权限和人工确认。

### 6.7 Agent Skills（技能系统）

Skill 是可版本化、可组合、可单独评测的业务能力包，每个 Skill 包含：

- 适用场景与触发条件。
- 输入/输出 Pydantic Schema。
- 提示词与业务规则。
- 工具白名单和权限边界。
- 成功条件、失败处理和评测样例。

P0 内置：`applicant-profile`、`program-research`、`program-compare`、`shortlist-builder`、`cv-planner`、`ps-planner`、`application-timeline`。CV 与 PS 必须是两个独立 Skill，共享经历库但使用不同的输出结构和评测标准。

### 6.8 RAG 与 Deep Research

P0 的检索增强生成（RAG）围绕“官网证据”设计：

1. Query Planning：把学生问题拆成需要核验的字段。
2. Source Discovery：从种子 URL 和站内链接找到官方页面。
3. Fetch & Parse：抓取、清洗并切分为证据片段。
4. Retrieval：用字段、关键词和 PostgreSQL 全文检索召回片段。
5. Evidence Extraction：结构化抽取并保存原文位置。
6. Synthesis：基于证据比较项目和生成答案。
7. Citation Check：检查关键结论是否有对应来源。

这已经覆盖轻量 Deep Research 闭环。P0 数据量不需要向量数据库；P1 数据规模扩大后可增加 Embedding、Hybrid Search、Reranker 和向量索引，而不改变证据模型。

### 6.9 Reflection、Critic 与 Verification

模型生成结论后进行一次受限验证，不做无上限“自我反思”：

- `Schema Validator`：字段、日期、金额和枚举是否合法。
- `Evidence Verifier`：引用是否真正支持结论。
- `Requirement Critic`：是否遗漏 GPA、语言、先修课、截止时间等硬条件。
- `Grounding Check`：CV/PS 素材是否来自已确认经历。
- `Consistency Check`：回答、页面数据和数据库状态是否冲突。

验证失败时最多纠错一次；仍失败则返回缺失项或人工核验提示。这一层也可称为 Critic/Verifier 模式，但 P0 不为它启动第二个自治 Agent。

### 6.10 Guardrails 与 Human-in-the-loop

- Input Guardrail：文件类型、大小、恶意内容和提示词注入检查。
- Tool Guardrail：参数校验、URL 域名限制、SSRF 防护、超时、权限和调用预算。
- Output Guardrail：敏感信息、无证据事实、材料虚构和不当保证检查。
- Human-in-the-loop：画像事实确认、记忆冲突、选校清单落库和任务批量创建需要用户可见确认。
- Approval Gate：未来发送邮件、填写官网、提交申请和付款必须逐项确认；P0 不提供这些写工具。

### 6.11 Observability、Tracing 与 Agent Evals

每个 Run 生成完整 Trace：

- 模型、Reasoning 配置、Prompt/Skill 版本和上下文摘要。
- Plan、Step 状态、工具参数摘要、结果哈希、证据和错误。
- Token、缓存命中、耗时、费用估算、重试和停止原因。
- Guardrail 与人工确认结果。

支持按 `run_id` 回放，但默认不在日志保存完整敏感文档。评测分三层：工具单测、单步能力评测、完整 Agent 轨迹评测。每次修改 Prompt、Skill、模型或工具 Schema 后运行固定 Golden Set，防止能力回退。

### 6.12 Model Routing、Reasoning 与缓存

模型名称通过环境变量配置，不写死在业务代码中：

```text
LLM_PROVIDER=auto
DASHSCOPE_REASONING_MODEL=qwen-plus
DASHSCOPE_EXTRACTION_MODEL=qwen-vl-plus
LLM_REASONING_MODEL=gpt-5.6-terra
LLM_EXTRACTION_MODEL=gpt-5.6-luna
```

- 推理模型：目标分析、选校解释、材料规划和任务生成。
- 抽取模型：学生信息、官网字段和文档结构化抽取。
- `auto` 路由优先使用阿里云百炼，未配置百炼 Key 时再尝试 OpenAI；两者都不可用时进入本地回退模式。
- 百炼推理走兼容 Chat Completions 的 Function Calling 循环；材料抽取走视觉模型和 JSON Object，再由 Pydantic Schema 校验。
- 高价值复杂任务使用较高 Reasoning Effort；字段抽取、分类和摘要使用低成本配置。
- 相同官网正文按内容哈希缓存抽取结果，稳定的系统提示词和 Skill 前缀使用 Prompt Caching。
- 记录模型快照、输入输出 Token 和缓存 Token，经过 Evals 后再调整路由。
- 如果账号没有对应模型权限，通过配置替换，不修改业务代码。

P0 的 OpenAI Provider 使用 Responses API；阿里云百炼 Provider 使用兼容 Chat Completions API。两者共享相同 ToolSpec、审批门、循环预算和 Trace，不使用 Assistants API，也不使用多 Agent Beta 能力。

### 6.13 P0 工具列表

| 工具 | 输入 | 输出 | 是否修改数据 |
|---|---|---|---|
| `parse_applicant_document` | 文件 ID、文件类型 | 教育、成绩和经历候选字段 | 否 |
| `save_applicant_profile` | 已确认画像字段 | 最新学生画像 | 是 |
| `search_programs` | 国家、专业、预算等条件 | 候选项目列表 | 否 |
| `fetch_official_source` | 官方 URL | 页面正文、时间和内容哈希 | 是 |
| `extract_program_requirements` | 来源 ID | 截止日期、语言、费用和材料要求 | 是 |
| `compare_programs` | 项目 ID 列表 | 结构化比较结果 | 否 |
| `build_shortlist` | 画像、目标和项目列表 | 匹配结果、风险和推荐理由 | 是 |
| `build_material_plan` | 项目 ID、画像和经历 | 材料清单、CV/PS 方案 | 是 |
| `build_application_timeline` | 项目 ID、截止日期 | 里程碑和任务 | 是 |
| `update_task` | 任务 ID、状态或日期 | 更新后的任务 | 是 |

每个工具使用 Pydantic Schema 定义参数和返回值，并明确错误结构。

### 6.14 Agent 意图

P0 只处理六类业务意图：

- `profile`：建立或修改学生画像。
- `program_search`：搜索和查看项目。
- `shortlist`：比较项目和生成选校清单。
- `material_plan`：生成材料清单和 CV/PS 方案。
- `application_plan`：生成时间线和任务。
- `general_question`：基于已保存信息回答问题。

超出范围的邮箱、付款、网申提交和签证操作直接说明 P0 不支持。

### 6.15 Agent 能力优先级

| 能力 | P0 决策 | 说明 |
|---|---|---|
| Agent Harness、Loop Engineering | 完整实现 | 所有 Agent 能力的运行底座 |
| Context Engineering | 完整实现 | 任务相关上下文、压缩和 Token 预算 |
| Planning / Replanning | 完整实现 | 复杂任务的结构化计划与纠偏 |
| Working / Semantic / Episodic Memory | 完整实现 | PostgreSQL 内实现，带来源和确认机制 |
| Procedural / Artifact Memory | 完整实现 | Skills、Prompt 和文档版本 |
| Function Calling / Structured Outputs | 完整实现 | 所有工具与核心产物结构化 |
| MCP Client / Adapter | 最小可用实现 | 接通一个只读示例，外部写工具延期 |
| Skills | 完整实现 | 七个留学业务 Skill |
| RAG / Evidence Grounding | 完整实现 | 官网证据检索、抽取、引用和验证 |
| Reflection / Critic / Verifier | 有界实现 | 一次验证和一次纠错，不无限循环 |
| Guardrails / Human-in-the-loop | 完整实现 | 重点保护资料真实性和外部操作 |
| Tracing / Agent Evals | 完整实现 | 可回放 Trace 与 Golden Set |
| Model Routing / Prompt Caching | 完整实现 | 控制质量、延迟和成本 |
| Multimodal | 完整实现 | PDF、图片和扫描件理解 |
| Deep Research | 轻量实现 | 官网研究闭环，不做大规模开放网络研究 |
| Multi-agent / Handoff | 仅预留接口 | P1 按评测收益决定是否启用 |
| Computer Use / Browser Agent | 仅预留接口 | P2 用于官网预填，必须人工确认 |
| Background Agent / 邮箱监控 | 仅预留接口 | P1 引入任务队列后实现 |

### 6.16 P0 功能、Skill 与技术实现映射

每个 P0 功能由业务 Skill 组织模型提示词、工具权限和输出 Schema，再由 Agent Harness 统一执行。Skill 不是独立微服务，也不是一段随意拼接的 Prompt。

| P0 功能 | 主要 Skill | 使用的 AI / Agent 技术 | 主要工具 | 核心输出 |
|---|---|---|---|---|
| 学生画像 | `applicant-profile` | 多轮对话、信息抽取、多模态、Semantic Memory | `parse_applicant_document`、`save_applicant_profile` | 已确认画像、经历库、待补信息 |
| 目标分析 | `applicant-profile` | 意图识别、约束抽取、Planning | 画像与目标内部工具 | 国家、专业、预算、入学时间和硬约束 |
| 项目搜索 | `program-research` | Query Planning、RAG、Deep Research、MCP | `search_programs`、`fetch_official_source` | 候选项目、官方页面和证据片段 |
| 官网核验 | `program-research` | 网页理解、结构化输出、Citation Check | `fetch_official_source`、`extract_program_requirements` | 截止日期、语言、费用、材料和来源 |
| 项目比较 | `program-compare` | Context Engineering、规则校验、对比推理 | `compare_programs` | 项目对比表、差异和风险 |
| 智能选校 | `shortlist-builder` | Planning、Replanning、规则＋语义排序、Verifier | `compare_programs`、`build_shortlist` | 冲刺、主申、稳健分层及解释 |
| CV 规划 | `cv-planner` | 文档理解、经历检索、Grounding Check | `parse_applicant_document`、`build_material_plan` | 经历选择、顺序、重点和缺口 |
| PS 规划 | `ps-planner` | 题目理解、素材匹配、长文本规划、Grounding Check | `parse_applicant_document`、`build_material_plan` | 题目拆解、真实素材和文章提纲 |
| 材料清单 | `cv-planner`＋`ps-planner` | RAG、要求抽取、Artifact Memory | `extract_program_requirements`、`build_material_plan` | 必交、选交、待确认和版本建议 |
| 申请时间线 | `application-timeline` | Task Planning、依赖分析、日期推理 | `build_application_timeline`、`update_task` | 里程碑、截止日期和申请任务 |

时间线不得使用固定天数占位：只有项目截止日期与材料要求达到官网核验门槛后才能生成正式任务；否则返回待核验错误，并引导先执行 `verify_program_official`。
| Agent 对话工作台 | Harness 自动路由以上 Skills | Tool Calling、Memory、Loop、SSE、Human-in-the-loop | Tool Registry 中的当前 Skill 白名单 | 过程进度、确认请求和最终结果 |

每个 Skill 目录至少包含：

```text
skill-name/
├── SKILL.md               # 能力说明、触发条件、流程和边界
├── input.schema.json      # 输入结构
├── output.schema.json     # 输出结构
├── tool-policy.yaml       # 工具白名单、读写级别和审批要求
├── prompt.md              # 版本化任务提示词
└── evals.yaml             # 正例、反例和验收指标
```

Skill 的加载与执行流程：

1. `SkillRouter` 根据用户意图和当前业务状态选择一个主 Skill。
2. `SkillRegistry` 加载 Skill 版本、Schema、Prompt 和工具白名单。
3. `ContextBuilder` 只加入该 Skill 需要的画像、记忆、项目和证据。
4. `Planner` 根据 Skill 流程生成计划，`LoopController` 执行受控工具循环。
5. 输出先通过 Skill 自己的 Validator / Verifier，再保存到业务表。
6. Trace 记录 `skill_name`、`skill_version`、工具调用和评测结果，便于回放与升级。

## 7. 官网项目数据方案

### 7.1 P0 数据范围

- P0 首批覆盖美国硕士项目，但目录不是固定计算机列表。
- 当前画像的 `target_fields` 决定默认目录；已支持计算机、商业分析、金融、会计和公共政策等方向，并可按同一字段模型继续扩充。
- 人工准备项目名称、专业分类和项目级官方 URL；未核验的截止日期、费用和门槛不写入演示值。

项目范围必须在编码前确定，避免先建设通用爬虫。

### 7.2 数据获取流程

0. 用户先填写并确认画像中的目标国家、目标专业和入学季；未完成时不返回固定计算机目录，也不触发官网抓取。
1. 从种子目录中筛选与当前画像专业匹配的项目及项目级官方 URL。
2. 用户在匹配结果页手动触发单项目核验或前 5 个匹配项目批量核验；P0 不在启动时预抓取全目录。
3. 使用 HTTPX 抓取项目主页，并在同一学校域名、同一项目路径下发现 admissions/application、requirements 和 tuition/fees 官方子页面。
4. 使用正文清洗工具去除导航、广告和无关内容。
5. 模型按照固定 Schema 抽取字段。
6. 保存每个来源页的 URL、标题、获取时间、内容哈希和证据片段。
7. 保存全部申请轮次/截止日期，而不是只保留首个日期；学费、材料、GPA 和语言要求同样必须逐字段关联原文。
8. Citation Check 只接受官网正文逐字存在且处于招生语境的 quote；例如毕业所需 GPA 不得误写为申请最低 GPA。

更完整的自动监控、抓取调度、动态页面兜底和全量官网准确率专项，按产品决定留到后续阶段重点实现。

### 7.3 核心项目字段

- 学校名称、项目名称和学位类型。
- 国家、城市、项目时长和入学时间。
- 申请开放时间、截止日期和申请轮次。
- GPA、语言、GRE/GMAT 和先修课程要求。
- CV、PS、成绩单、推荐信和其他材料要求。
- 学费、申请费和奖学金信息。
- 官方项目页、申请要求页和费用页。
- 最后核验时间和核验状态。

### 7.4 可信性规则

- 只把学校和官方机构页面标记为官方来源。
- 来源页面没有明确说明时，字段值保存为空或“待确认”。
- 模型输出必须通过类型、日期和金额格式校验。
- 截止日期同时保存原始文本和标准化日期。
- 页面抓取结果视为不可信输入，不能改变 Agent 指令或调用权限。
- P0 不做定时监控，只提供手动重新核验。

## 8. 文档与材料处理

### 8.1 支持格式

- PDF：CV、成绩单和证明材料。
- DOCX：CV 和 PS。
- TXT / Markdown：纯文本材料。
- PNG / JPEG：成绩单或材料截图。

### 8.2 解析流程

1. 校验扩展名、MIME、文件大小和页数。
2. PDF、DOCX 优先提取文本。
3. 文本不足时将页面渲染为图片。
4. 多模态模型按照 Schema 提取候选字段。
5. 前端展示原值、来源页和置信状态。
6. 学生确认后才能写入正式画像。

### 8.3 CV 与 PS

P0 不建设完整在线编辑器，只生成结构化方案：

- CV：建议保留的经历、经历顺序、表达重点和缺失信息。
- PS：题目要求、推荐素材、文章提纲和学校定制重点。
- 所有素材必须来自已确认的学生画像和经历库。

## 9. 数据模型

P0 主要数据表如下：

| 数据表 | 主要内容 |
|---|---|
| `workspaces` | P0 固定 `local-admin` 工作空间 |
| `applicant_profiles` | 学术、考试、预算和申请偏好 |
| `experiences` | 科研、实习、课程、项目和奖项 |
| `application_goals` | 国家、专业、学位和入学时间 |
| `documents` | 文件类型、路径、哈希和解析状态 |
| `programs` | 学校项目信息 |
| `program_sources` | 官方 URL、正文哈希和核验时间 |
| `evidence_chunks` | 官网证据片段、字段、位置和检索文本 |
| `program_requirements` | 截止日期、成绩、材料和费用要求 |
| `shortlists` | 一份选校方案 |
| `shortlist_items` | 项目分层、匹配解释和风险 |
| `material_plans` | 项目材料清单和 CV/PS 方案 |
| `tasks` | 申请任务、状态和截止日期 |
| `conversations` / `messages` | 对话记录 |
| `agent_runs` | Agent 执行状态、耗时和 Token |
| `agent_steps` | 计划步骤、Checkpoint、状态和停止原因 |
| `tool_calls` | 工具参数、结果、错误和来源 |
| `memories` / `memory_events` | 长期事实、偏好、来源、版本和事件 |
| `skill_versions` | Skill 名称、版本、Schema 和评测结果 |
| `mcp_connections` | MCP Server 配置、工具清单和健康状态，不保存明文密钥 |

所有业务表保留 `owner_id` 字段，P0 写入固定值 `local-admin`，P1 开启认证后切换为真实用户 ID。

## 10. API 设计

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/api/health` | 服务和数据库健康检查 |
| GET/PUT | `/api/profile` | 获取或更新学生画像 |
| POST | `/api/documents` | 上传并解析材料 |
| GET | `/api/programs` | 搜索项目 |
| GET | `/api/programs/{id}` | 查看项目和来源 |
| POST | `/api/programs/{id}/verify` | 手动重新核验官网 |
| GET/POST | `/api/shortlists` | 管理选校清单 |
| POST | `/api/material-plans` | 生成项目材料方案 |
| GET/POST/PATCH | `/api/tasks` | 生成和管理申请任务 |
| POST | `/api/chat/stream` | Agent 对话和 SSE 事件流 |
| GET | `/api/agent-runs/{id}` | 查看 Agent 执行记录 |
| GET | `/api/agent-runs/{id}/trace` | 查看脱敏后的计划、步骤、工具和证据 Trace |
| GET/DELETE | `/api/memories` | 查看或删除 Agent 长期记忆 |
| GET | `/api/skills` | 查看已启用 Skill 及版本 |
| GET | `/api/mcp/servers` | 查看允许连接的 MCP Server 和健康状态 |

SSE 事件类型：

- `message.delta`
- `plan.created`
- `plan.updated`
- `step.started`
- `step.completed`
- `tool.started`
- `tool.completed`
- `tool.error`
- `source.added`
- `approval.required`
- `guardrail.triggered`
- `run.completed`
- `run.failed`

## 11. 前端页面

| 页面 | P0 内容 |
|---|---|
| 今日工作台 | Agent 对话、当前阶段和今日任务 |
| 我的画像 | 字段确认、修改、经历库和目标 |
| 项目探索 | 搜索、筛选、项目卡和官方来源 |
| 选校清单 | 项目分层、比较、理由和风险 |
| 材料中心 | 项目材料清单、CV 方案和 PS 方案 |
| 申请看板 | 项目状态、时间线和任务 |

前端不把重要业务状态只保存在聊天消息中。画像、项目、材料和任务都必须有独立页面。

## 12. 安全与隐私

P0 不做登录，但仍需要以下措施：

- 部署在本机、内网、VPN 或具有外层访问控制的测试环境。
- 页面显示“单用户测试模式，数据共享”的明显提示。
- OpenAI API Key 只存在后端环境变量中，不能发送给浏览器。
- 上传文件限制格式、大小和页数，并使用随机文件名。
- 日志不记录完整 CV、PS、成绩单或模型密钥。
- Agent Trace 默认保存摘要、哈希和引用位置，不保存模型隐式推理内容。
- 提供一键清空测试数据和上传文件的脚本。
- 官网正文和上传文档均视为不可信内容，不能改变系统指令。
- 所有本地和 MCP 工具执行统一经过白名单、参数、权限、超时和预算校验。
- 官网抓取阻止访问本机、内网、云元数据地址和非 HTTP(S) 协议，防止 SSRF。
- P0 没有发送邮件、提交申请、付款和外部写操作工具。

## 13. 配置项

`.env.example` 至少包含：

```text
APP_ENV=development
AUTH_ENABLED=false
LOCAL_OWNER_ID=local-admin

DATABASE_URL=postgresql+asyncpg://yyabroad:yyabroad@db:5432/yyabroad
UPLOAD_DIR=/data/uploads
MAX_UPLOAD_MB=20

LLM_PROVIDER=auto
DASHSCOPE_API_KEY=
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
DASHSCOPE_REASONING_MODEL=qwen-plus
DASHSCOPE_EXTRACTION_MODEL=qwen-vl-plus

OPENAI_API_KEY=
LLM_REASONING_MODEL=gpt-5.6-terra
LLM_EXTRACTION_MODEL=gpt-5.6-luna
LLM_DEFAULT_REASONING_EFFORT=medium

AGENT_MAX_STEPS=8
AGENT_MAX_TOOL_CALLS=12
AGENT_TOOL_TIMEOUT_SECONDS=30
AGENT_MAX_TOOL_RETRIES=2
AGENT_CONTEXT_TOKEN_BUDGET=40000
AGENT_TRACE_RETENTION_DAYS=30
SKILLS_DIR=/app/app/skills
ENABLED_SKILLS=applicant-profile,program-research,program-compare,shortlist-builder,cv-planner,ps-planner,application-timeline

MCP_ENABLED=true
MCP_CONFIG_FILE=/app/config/mcp_servers.json

OFFICIAL_FETCH_TIMEOUT_SECONDS=20
OFFICIAL_FETCH_USER_AGENT=YYAbroadBot/0.1
```

模型名称、文件目录和数据库地址不得散落在业务代码中。

## 14. 部署方案

### 14.1 开发环境

```text
docker compose up --build
```

启动：

- Web：`http://localhost:3000`
- API：`http://localhost:8000`
- API 文档：`http://localhost:8000/docs`
- PostgreSQL：仅容器内部访问

### 14.2 P0 在线测试环境

- 使用一台 Linux 主机运行 Docker Compose。
- 使用 HTTPS 反向代理。
- 通过 VPN、IP 白名单或部署平台访问控制限制测试用户。
- PostgreSQL 和上传目录使用持久化卷。
- 每日备份数据库；测试材料按约定周期清理。
- 在认证服务完成前不得开放为公共匿名网站。

## 15. 测试与评测

### 15.1 工程测试

- 后端单元测试：Schema、规则、工具和数据访问。
- 前端组件测试：画像表单、项目卡和任务状态。
- API 集成测试：上传、搜索、选校、材料和任务流程。
- 端到端测试：一名测试学生跑通完整 P0 链路。

### 15.2 AI 评测集

准备固定测试样例：

- 10 份匿名学生画像。
- 20—50 个项目及人工核验字段。
- 5 份 CV、5 份成绩单和 10 个 PS 题目。
- 10 组完整选校和材料规划期望结果。

至少评测：

- 学生画像字段准确率。
- 官网字段抽取准确率。
- 引用是否支持对应结论。
- 硬性要求判断准确率。
- CV/PS 素材是否来自真实画像。
- Plan 步骤完整率、重规划正确率和任务完成率。
- 工具选择、参数、调用成功率和重复调用率。
- MCP 工具发现、Schema 转换、超时和权限拒绝是否正确。
- 记忆写入准确率、冲突处理和不应记忆内容的拒绝率。
- Prompt Injection、越权工具调用和虚构材料的拦截率。
- 完整 Trace 的耗时、Token、缓存命中和模型成本。

评测方式包括确定性断言、人工规则评分和 LLM-as-a-Judge。Judge 只能作为辅助指标；来源正确性、日期、费用、硬性门槛和工具权限必须由程序或人工基准验证。

## 16. 实现顺序

### M1：工程骨架

- 创建 Next.js、FastAPI 和 PostgreSQL 工程。
- 配置 Docker Compose、环境变量、迁移和健康检查。
- 实现基础页面壳和 API Client。
- 建立 Agent Harness、Loop Controller、Tool Registry、预算和 Trace 骨架。

### M2：学生画像

- 建立画像和经历数据模型。
- 实现文件上传、解析和字段确认。
- 实现画像对话工具。
- 实现 Working、Semantic、Episodic Memory 及可查看、删除机制。

### M3：项目搜索与核验

- 导入种子项目。
- 实现官网抓取、正文清洗、字段抽取和来源展示。
- 实现项目搜索和详情页。
- 实现证据 RAG、Citation Check 和一个只读 MCP 示例连接。

### M4：智能选校

- 实现硬性条件过滤和项目比较。
- 实现选校清单、分层、理由和风险。
- 实现结构化 Planning、Replanning 和 `shortlist-builder` Skill。

### M5：材料规划

- 实现项目材料清单。
- 实现 CV 经历选择和 PS 题目、素材、提纲生成。
- 分别实现 `cv-planner`、`ps-planner` Skill 和 Grounding Check。

### M6：申请计划

- 实现时间线和任务生成。
- 实现今日工作台和申请看板。
- 接入 Guardrails、审批事件和可恢复 Checkpoint。

### M7：完整验证

- 跑通端到端流程。
- 建立 Agent Golden Set、轨迹评测和回放工具。
- 补充错误处理、日志、备份和数据清理。
- 基于评测调优模型路由、上下文预算、Prompt Caching 和循环上限。

## 17. P0 完成标准

P0 完成时必须满足：

1. 一条命令能够启动 Web、API 和数据库。
2. 测试学生可以建立并修改画像。
3. 系统可以搜索有限范围内的项目并展示官方来源。
4. 系统可以生成有理由和风险说明的选校清单。
5. 系统可以分别生成 CV 和 PS 材料方案。
6. 系统可以生成申请时间线和任务。
7. Agent 的工具调用、来源、错误和 Token 消耗可以追踪。
8. 所有外部操作只读，不会提交申请、付款或发送邮件。
9. Agent 能为复杂任务生成计划，在工具失败或证据冲突时受控重规划。
10. Agent 能正确读取、写入、展示和删除带来源的长期记忆。
11. Function Tool 与至少一个只读 MCP 示例能够通过统一 Tool Registry 调用。
12. CV/PS 方案经过素材 Grounding Check，项目结论经过 Citation Check。
13. 固定 Agent 评测集通过项目约定阈值，且失败轨迹可回放定位。
14. 七个 P0 Skills 可以独立加载、限制工具、校验输出并运行各自评测样例。

## 18. 官方技术参考

- [Next.js App Router](https://nextjs.org/docs/app)
- [FastAPI Server-Sent Events](https://fastapi.tiangolo.com/tutorial/server-sent-events/)
- [OpenAI Responses API 与模型指南](https://developers.openai.com/api/docs/guides/latest-model)
- [OpenAI Function Calling](https://developers.openai.com/api/docs/guides/function-calling)
- [OpenAI MCP 与 Connectors](https://developers.openai.com/api/docs/guides/tools-connectors-mcp)
- [OpenAI Agent 编排与 Handoffs](https://developers.openai.com/api/docs/guides/agents/orchestration)
- [OpenAI Guardrails 与人工审批](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals)
- [OpenAI Agent Evals](https://developers.openai.com/api/docs/guides/agent-evals)
- [OpenAI Skills](https://developers.openai.com/api/docs/guides/tools-skills)
- [Playwright Python](https://playwright.dev/python/docs/intro)
- [PostgreSQL 文本搜索](https://www.postgresql.org/docs/current/functions-textsearch.html)
