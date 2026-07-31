# Agent Identity 清单

本清单按参赛指南附录 A 的字段编写。机器可读版本位于 `configs/agent_identities.json`。

## 1. FeedbackQualityAgent

| 字段 | 内容 |
|---|---|
| Name | FeedbackQualityAgent |
| Role | 稀疏反馈分析 |
| Capabilities | 校验数据模式、统计稀疏度、生成可复现模拟数据；不能审批发布 |
| Inputs | 反馈数据快照或模拟场景配置 |
| Outputs | 数据清单、稀疏度摘要、输入哈希 |
| Dependencies | SparseFeedbackAuditSkill |
| Decision Boundary | 真实数据必须先授权和脱敏；不训练或替换生产模型 |
| Trace | 记录数据模式、种子、稀疏度、产物路径 |

## 2. LifecycleClassificationAgent

| 字段 | 内容 |
|---|---|
| Name | LifecycleClassificationAgent |
| Role | 生命周期分类评测 |
| Capabilities | 计算 Accuracy、Macro-F1、分类别指标和混淆矩阵 |
| Inputs | 标签、稳定基线预测、候选预测 |
| Outputs | 分类评测和版本差值 |
| Dependencies | LifecycleClassificationEvaluationSkill |
| Decision Boundary | 分类提分不能单独批准整体模型上线 |
| Trace | 记录口径、样本数和指标差值 |

## 3. RecommendationAgent

| 字段 | 内容 |
|---|---|
| Name | RecommendationAgent |
| Role | 商品推荐分群评测 |
| Capabilities | 计算 Recall/NDCG/HitRate/Coverage，并评估新用户、长尾和复购 |
| Inputs | 相关商品、基线排序、候选排序、训练期分群特征 |
| Outputs | 总体与分群指标、样本充分性 |
| Dependencies | SegmentedRecommendationEvaluationSkill |
| Decision Boundary | 不以总体指标覆盖受保护分群；不修改生产流量 |
| Trace | 记录分群规则、样本数、K 值和指标 |

## 4. CrossTaskEvaluationAgent

| 字段 | 内容 |
|---|---|
| Name | CrossTaskEvaluationAgent |
| Role | 跨任务负迁移筛查 |
| Capabilities | 对齐分类与推荐结果，识别分类改善且推荐退化的风险 |
| Inputs | 分类评测、推荐评测、门禁策略 |
| Outputs | 风险信号、受损分群、消融建议 |
| Dependencies | NegativeTransferScreeningSkill |
| Decision Boundary | 只作筛查，不作因果证明 |
| Trace | 记录阈值、证据等级、受损分群和因果边界 |

## 5. ReleaseGovernanceAgent

| 字段 | 内容 |
|---|---|
| Name | ReleaseGovernanceAgent |
| Role | 发布门禁、灰度与回滚规划 |
| Capabilities | 阻断整体替换，生成仅分类 5% 灰度和回滚计划 |
| Inputs | 风险信号、策略、候选组件 |
| Outputs | 发布决定、灰度计划、回滚计划 |
| Dependencies | ReleaseGateAndRollbackSkill |
| Decision Boundary | 只生成计划；真实执行必须人工审批 |
| Trace | 记录策略版本、门禁理由、审批要求和回滚目标 |

## 6. KnowledgeEvidenceAgent

| 字段 | 内容 |
|---|---|
| Name | KnowledgeEvidenceAgent |
| Role | 实验知识与证据沉淀 |
| Capabilities | 保存 Trace、共享状态、SQLite 记录、报告和哈希 |
| Inputs | 数据、评测、门禁和灰度产物 |
| Outputs | 实验记录、运行报告、完整性清单 |
| Dependencies | ExperimentEvidenceMemorySkill |
| Decision Boundary | 不保存密钥或未授权真实数据；不混淆模拟与生产证据 |
| Trace | 记录实验编号、输入哈希和幂等状态 |

## 协同关系

FeedbackQualityAgent 提供可信数据上下文；分类和推荐 Agent 可独立评测；CrossTaskEvaluationAgent 负责汇总而不改变原始指标；ReleaseGovernanceAgent 依据版本化策略形成决定；KnowledgeEvidenceAgent 只在证据完整时封存运行记录。任一必需输入缺失都进入阻断或不可验证状态。
