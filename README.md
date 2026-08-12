# FastAgent

> 助力每一个梦想 🚀 —— 一个面向实践的 AI Agent 学习项目

FastAgent 是一个**面向实践**的 AI Agent 学习项目，通过示例、文档、练习与工程工具，帮助学习者逐步理解并实践 AI Agent。

无论你是刚接触智能体的新手，还是希望进一步了解 Agent 工程化落地的开发者，都可以在这里找到一条从**概念学习 → 示例运行 → 工程实践 → 评测与追踪**的学习路径。

## ✨ 项目亮点

* **从概念到实践**：从 AI Agent 基础知识、Harness 调度层，到工程落地与验收，形成完整学习链路。
* **可运行的示例**：提供多个 Python 示例，帮助快速体验 Agent 的基本工作流程。
* **在线练习入口**：提供 Python 知识点与练习入口，方便边学边练。
* **评测与追踪能力**：包含 Agent 评测模块和执行追踪工具，帮助分析 Agent 的执行效果与性能。
* **跨工具工作流规范**：提供结构化工作流程 Skill，可配合 WorkBuddy、Claude Code、Codex、Cursor 等工具使用。
* **社区共建**：欢迎通过 Issue 和 Pull Request 一起完善项目。

---

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/limouren2000/FastAgent.git
cd FastAgent
```

### 2. 安装依赖

建议先创建 Python 虚拟环境：

```bash
python3 -m venv .venv
```

Linux / macOS：

```bash
source .venv/bin/activate
```

Windows：

```bash
.venv\Scripts\activate
```

然后安装项目依赖：

```bash
pip install -r requirements.txt
```

### 3. 运行第一个 FastAgent 示例

```bash
python3 examples/hello_fastagent.py
```

预期输出：

```text
Hello, FastAgent! Welcome to FastAgent.
```

### 4. 尝试 Calculator Agent

运行一个更完整的 Agent 示例：

```bash
python3 examples/calculator_agent.py
```

通过这个示例可以进一步了解 Agent 的基本调用流程。

### 5. 运行测试

在修改代码或提交 Pull Request 前，建议运行：

```bash
python3 -m pytest
```

确保已有功能能够正常工作。

### 6. 尝试执行追踪

FastAgent 提供了轻量级的 AgentTracer，可用于观察 Agent 执行过程中的步骤和耗时：

```bash
python -X utf8 examples/tracer_demo.py
```

第一次接触项目时，建议按照下面的顺序体验：

```text
Hello FastAgent
      ↓
Calculator Agent
      ↓
AgentTracer
      ↓
阅读工程与评测文档
```

---

## 🔎 AgentTracer —— Agent 执行追踪

AgentTracer 是一个轻量级的 Agent 执行追踪工具，可以帮助观察任务执行过程并定位耗时较高的步骤。

核心能力：

* **嵌套步骤计时**：通过 `with tracer.span("步骤名")` 记录执行时间。
* **树形可视化**：以树形结构展示 Agent 的执行过程。
* **JSON 导出**：可将追踪结果导出为结构化 JSON 数据。

快速示例：

```python
from fastagent import AgentTracer

tracer = AgentTracer(name="我的Agent")

with tracer.span("搜索信息", metadata={"tool": "SearchAPI"}):
    with tracer.span("调用搜索引擎"):
        ...
    with tracer.span("解析结果"):
        ...

tracer.print_tree()
print(tracer.to_json())
```

运行完整示例：

```bash
python -X utf8 examples/tracer_demo.py
```

---

## 📁 目录结构

```text
FastAgent/
├── fastagent/                         # Agent、Memory、Skill 与内置工具等核心代码
│   └── tools/                         # Calculator、Clock、文件读写等内置工具
├── fastagent_eval/                    # Agent 评测任务运行与打分模块
├── fastagent_trace/                   # Agent 执行追踪与记录模块
├── examples/                          # 可运行的示例代码
├── docs/                              # 技术文档、快速开始与工程实践说明
├── evals/                             # 示例评测任务数据
├── tests/                             # 单元测试与回归测试
├── my_skills/                         # 可复用的 Agent Skills 集合
├── 工作流程规范/                       # 跨工具工作流 Skill
├── AI_Agent.md                        # AI Agent 科普指南
├── PYTHON知识点与练习网站              # Python 学习与练习入口
├── AGENTS.md                          # AI 代理协作约定
├── CONTRIBUTING.md                    # 项目贡献指南
├── pyproject.toml                     # Python 包与测试配置
└── requirements.txt                   # 项目依赖清单
```

仓库中的 `PYTHON知识点与练习网站` 还提供了 Python 知识点与练习入口，可用于补充基础知识。

---

## 📚 文档导览

| 文档                                                        | 说明                                   |
| --------------------------------------------------------- | ------------------------------------ |
| [AI Agent 科普指南](AI_Agent.md)                              | 了解智能体的核心能力、基本架构与常见应用。                |
| [Harness 技术介绍及运用](docs/harness技术介绍及运用.md)                 | 理解 Harness 调度层如何连接模型、记忆与工具。          |
| [AI Agent 工程落地与验收清单](docs/agent-engineering-checklist.md) | 通过任务契约、风险分级、评测与可观测性推动 Agent 工程落地。    |
| [FastAgent 架构说明](docs/architecture.md)                    | 了解 FastAgent 的核心模块、职责边界与整体协作方式。      |
| [评测快速开始](docs/evaluation-quickstart.md)                   | 快速运行基础评测并了解评测结果。                     |
| [执行追踪快速开始](docs/trace-quickstart.md)                      | 使用执行追踪观察 Agent 的执行步骤、耗时与调用关系。        |
| [工作流程规范](工作流程规范/README.md)                                | 使用结构化流程规划、执行和检查复杂任务。                 |
| [贡献指南](CONTRIBUTING.md)                                   | 了解提交 Issue、代码修改和 Pull Request 的相关规范。 |

---

## 🧠 推荐学习路径

### 1. 入门：建立 Agent 基础认知

阅读：

[AI Agent 科普指南](AI_Agent.md)

了解 Agent 的核心概念、基本能力与常见应用。

### 2. 运行：体验第一个 Agent

运行：

```bash
python3 examples/hello_fastagent.py
```

随后尝试：

```bash
python3 examples/calculator_agent.py
```

通过实际运行理解 Agent 的基本执行流程。

### 3. 进阶：理解 Agent 调度机制

阅读：

[Harness 技术介绍及运用](docs/harness技术介绍及运用.md)

进一步理解模型、记忆、工具以及调度层之间的关系。

### 4. 观察：分析 Agent 执行过程

运行 AgentTracer：

```bash
python -X utf8 examples/tracer_demo.py
```

观察 Agent 每一步的执行过程与耗时。

### 5. 评测：验证 Agent 效果

阅读：

[评测快速开始](docs/evaluation-quickstart.md)

学习如何通过评测任务分析 Agent 的执行效果。

### 6. 落地：进入工程实践

阅读：

[AI Agent 工程落地与验收清单](docs/agent-engineering-checklist.md)

学习如何从 Demo 进一步推进到可测试、可评估、可验收的工程实现。

---

## 💡 项目结构优化建议

随着项目功能持续扩展，可以考虑：

* 进一步明确 `fastagent/`、`fastagent_eval/` 和 `fastagent_trace/` 的职责边界。
* 在 `examples/` 与对应的 `docs/` 文档之间增加相互引用，降低新用户寻找示例的成本。
* 如果学习资料继续增加，可考虑将根目录中的学习材料逐步整理到 `docs/` 或独立的 `learning/` 目录。
* 根据核心模块、评测模块和追踪模块进一步划分 `tests/`，方便后续快速定位测试代码。

---

## 🤝 参与贡献

FastAgent 欢迎社区共同完善。

在开始贡献之前，请先阅读：

[CONTRIBUTING.md](CONTRIBUTING.md)

你可以通过以下方式参与：

* 🐛 **发现 Bug**：通过 Issue 描述问题和复现方式。
* 💡 **功能建议**：提出新的 Agent、工具或工程能力想法。
* 📖 **完善文档**：补充教程、示例和使用说明。
* 🧪 **增加测试**：完善单元测试和回归测试。
* 🚀 **提交代码**：通过 Pull Request 参与项目开发。

---

## 📄 许可证

本项目基于 MIT 许可证开源，详见 [LICENSE](工作流程规范/LICENSE)。

---

**FastAgent —— 助力每一个梦想，一起把 AI Agent 学明白、用起来。 🚀**
