# MCP、上下文增强与可观测说明

## MCP

MCP 是推荐可选项。当前原型未启动 MCP Server，采用 `configs/tool_adapter_contract.json` 作为等价集成契约，已说明：

- 协议和调用入口；
- 鉴权边界；
- 输入输出 Schema；
- 错误代码；
- 幂等键；
- 重试、审计和降级；
- 迁移到 MCP 的方式。

生产迁移只替换本地工具适配器，评测和门禁逻辑无需重写。

## RAG 与上下文

当前场景的初赛核心是结构化实验证据，不需要知识库文档检索，因此本地原型明确不实现知识库 RAG。按指南“未使用 RAG 时在其余三项至少实现两项”的要求，当前实现了三项：

1. **Agent 记忆存储**：SQLite 保存实验、输入哈希、评测和决定；
2. **共享状态管理**：`WorkflowContext` 和 `shared_state.json` 保存流程状态；
3. **轨迹可观测**：`trace.ndjson` 保存 Agent、Skill、状态、证据和 TraceId。

复赛若引入历史实验文本检索，可在 ExperimentEvidenceMemorySkill 内增加向量或关键词检索，但检索结果必须携带证据来源，不能覆盖当次实验真实指标。

## 可观测

当前覆盖：

- Trace：六个 Agent 和核心 Skill 的 Span 风格记录；
- Log：结构化 NDJSON，包含失败、风险、审批要求和证据路径；
- Metrics：分类、推荐、分群、样本数和覆盖率；
- 完整性：所有运行产物的 SHA-256。

复赛计划对接 OpenTelemetry 兼容语义和可观测后端，并补充端到端时延、工具成功率、失败重试、资源成本等指标。当前不宣称已接入线上观测平台。
