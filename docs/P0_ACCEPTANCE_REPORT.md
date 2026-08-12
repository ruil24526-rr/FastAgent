# YYAbroad P0 验收报告

验收日期：2026-08-12

结论：P0 需求闭环已实现，并在本地测试、生产构建和 Docker Compose 容器环境中通过验证。当前以单用户测试模式运行；认证、邮箱、日历、云盘和网申自动填写仍按 PRD 保持在 P1/P2。

## 一、产品闭环验收

| P0 需求 | 实现结果 | 验收证据 |
|---|---|---|
| Agent 对话工作台 | 通过 | SSE 返回计划、步骤、消息、安全事件和完成状态；Run/Step/ToolCall 可回放 |
| 学生画像与目标 | 通过 | 表单确认、经历库、文档候选抽取、对话保存审批门、JSON 导出和个人数据清空 |
| 项目搜索与官网来源 | 通过 | 只有画像确认且包含目标国家/专业后才返回匹配项目；支持计算机、商业分析、金融、会计、公共政策等方向并直达项目页；单项目与前 5 个匹配项目核验均为用户触发 |
| 智能选校 | 通过 | 冲刺/主申/相对稳健分层、评分理由、风险和硬性条件提示 |
| CV 与 PS 材料规划 | 通过 | 两个独立 Skill、仅使用已确认经历、独立结构、项目材料清单和缺口 |
| 材料版本管理 | 通过 | 通用/学校定制/已提交版本、文件登记、状态更新和上传前项目匹配检查 |
| 申请时间线与任务 | 通过 | 仅在截止日期和材料要求已有官网证据时倒排 6 个里程碑；未核验项目拒绝生成虚假日期 |
| 项目申请状态 | 通过 | 每个项目独立记录规划、材料、待提交、已提交、面试、Offer 等状态 |
| 记忆管理 | 通过 | 经确认后写入、保留来源、冲突旧版本停用、页面查看/逐条删除和整体导出/清空 |

## 二、技术方案 14 条完成标准

| # | 完成标准 | 结果与证据 |
|---|---|---|
| 1 | 一条命令启动 Web、API、数据库 | 通过；`docker compose up -d`，三个服务健康 |
| 2 | 建立并修改画像 | 通过；HTTP、页面和数据库测试 |
| 3 | 搜索项目并展示官方来源 | 通过；30 个跨专业硕士项目均有项目级官方 HTTPS 来源，默认结果由画像专业决定 |
| 4 | 选校理由和风险 | 通过；API 冒烟断言分层、理由和风险 |
| 5 | 分别生成 CV/PS 方案 | 通过；两个独立 Skill，输出结构不同且 Grounded |
| 6 | 申请时间线和任务 | 通过；已核验项目生成 6 个有日期任务，未核验项目通过安全门拦截 |
| 7 | 工具、来源、错误和 Token 可追踪 | 通过；Agent Run/Step/ToolCall/Usage Trace API |
| 8 | 无外部提交、付款或发信 | 通过；P0 Tool Registry 只有内部写入和公开信息只读工具 |
| 9 | Planning 与受控 Replanning | 通过；工具参数校验、调用预算、超时/重试、失败分类、`plan.updated` 恢复步骤测试 |
| 10 | 长期记忆读写展示删除 | 通过；API、页面和导出/清空测试 |
| 11 | Function Tool 与只读 MCP | 通过；MCP 通过统一 Tool Registry 调用并产生 ToolCall Trace |
| 12 | Grounding 与 Citation Check | 通过；材料只引用已确认 experience_id；项目字段只接受官网逐字 quote，过滤毕业 GPA 等非招生语境，未核验字段保持空值 |
| 13 | 固定评测集与失败回放 | 通过；11 条确定性 Skill 评测、23 条后端测试和 Trace API |
| 14 | 七个 P0 Skills 独立加载与限制工具 | 通过；最终输出强制通过 JSON Schema，失败最多纠错一次，结构化结果写入 Agent Run |

## 三、实际执行结果

```text
Ruff: All checks passed
Pytest: 23 passed
Skill evals: 7 packages / 11 cases passed
Vitest: 1 passed
ESLint: passed
Next.js production build: passed, 7 routes generated
Alembic: 0005_requirement_deadlines (head)
Docker: db/api/web healthy
HTTP smoke: complete P0 flow passed
```

HTTP 冒烟覆盖：健康检查、生产首页、画像和经历、画像/记忆导出、30 个跨专业项目和官方来源、画像驱动目录、选校、CV/PS、材料版本与上传前检查、时间线、项目申请状态、七个 Skills、统一 Tool Registry 下的只读 MCP、MCP Trace、Agent SSE、结构化输出和 Agent Trace。

## 四、运行边界

- 当前默认使用阿里云百炼 Qwen；已真实运行 Function Calling、官网多页读取/抽取和七个 Skill 的 JSON Schema 输出链路。
- 官网抓取不会随启动或未完成画像自动执行；更完整的抓取调度和官网准确率专项按产品决定留待后续重点实现。
- P0 单用户模式不能直接作为无访问控制的公网服务。认证开关和多用户数据隔离属于 P1。
- 种子目录不再填充演示费用、截止日期和门槛；未发现逐字官网证据时字段保持“待确认”。
