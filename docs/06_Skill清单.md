# 核心 Skill 清单

本项目的 Skill 是稳定任务能力，不是一次性提示词。完整机器可读字段见 `configs/skills.json`。

| Skill | 用途 | 关键输入 | 关键输出 | 失败处理 | 安全边界 |
|---|---|---|---|---|---|
| SparseFeedbackAuditSkill | 数据模式和稀疏反馈校验 | 场景、种子或数据清单 | 数据包、稀疏度、哈希 | 输入非法即停止 | 真实数据需授权和脱敏 |
| LifecycleClassificationEvaluationSkill | 生命周期分类独立评测 | 标签、基线与候选预测 | Macro-F1、分类别指标、混淆矩阵 | 空输入或长度不一致即失败 | 不能单独批准整体上线 |
| SegmentedRecommendationEvaluationSkill | 总体及分群推荐评测 | 相关商品、排序、训练期分群 | Recall/NDCG/HitRate/Coverage | 样本不足为 UNVERIFIABLE | 不用未来信息定义分群 |
| NegativeTransferScreeningSkill | 跨任务风险筛查 | 分类、推荐、策略 | 风险信号、受损分群、消融建议 | 缺证据则保守阻断 | 不作因果证明 |
| ReleaseGateAndRollbackSkill | 门禁、灰度和回滚计划 | 风险、策略、组件 | 决定、5% 计划、回滚计划 | 策略或证据缺失即阻断 | 真实执行必须人工审批 |
| ExperimentEvidenceMemorySkill | 证据和实验知识沉淀 | 实验编号、产物、决定 | Trace、SQLite、报告、哈希 | 写入失败则证据不完整 | 不保存密钥和未授权数据 |

## 版本与复用

- 当前版本：`0.1.0`。
- Skill 输入输出采用 JSON 可表达的数据结构。
- 阈值与规则不硬编码为行业标准，而是由版本化策略配置。
- 本地 Python 实现可替换为 AgentTeams Skill 包装或 MCP 工具调用，核心 Schema 保持不变。
- 每次调用均通过 Trace 关联输入证据和输出产物。
