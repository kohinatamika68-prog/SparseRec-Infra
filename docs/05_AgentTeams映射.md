# AgentTeams 映射与迁移说明

## 当前声明

本方案以 AgentTeams 作为多 Agent 协同设计基点。当前代码是为了初赛评审可本地复现而实现的参考运行器，映射了角色、任务、上下文、Skill 调用、状态追踪和审批边界；**未声称已经安装、部署或连接 AgentTeams 服务**。

## 能力映射

| 指南要求 | 当前本地证据 | AgentTeams 接入后的承载位置 |
|---|---|---|
| 角色编排 | 六个 Agent 类及 Identity JSON | 将六个 Identity 注册为独立职能角色 |
| 任务拆解 | `run_demo` 的闭环任务图 | 由团队任务分解和调度能力承载 |
| 上下文传递 | `WorkflowContext`、产物 URI、`shared_state.json` | 使用团队共享上下文和结构化任务消息 |
| 协同执行 | 分类与推荐职责分离，跨任务 Agent 汇总 | 将独立评测任务并行调度，汇总任务等待二者完成 |
| 状态追踪 | `trace.ndjson` 和共享状态 | 将任务状态与 TraceId 回写到 AgentTeams 运行状态 |
| Skill 调用 | 六个稳定 Python Skill 边界 | 以 Agent 可发现、可版本化的 Skill 分发 |
| 异常升级 | `UNVERIFIABLE` 和 `BLOCKED` | 进入人工复核任务，不允许静默通过 |
| 审批与回滚 | `human_approval_required`、回滚计划 | 由审批角色确认后才调用真实发布工具 |

## 任务拓扑

```text
反馈输入
  ↓
FeedbackQualityAgent
  ├─→ LifecycleClassificationAgent ─┐
  └─→ RecommendationAgent ──────────┤
                                    ↓
                         CrossTaskEvaluationAgent
                                    ↓
                         ReleaseGovernanceAgent
                                    ↓
                         KnowledgeEvidenceAgent
```

分类与推荐评测没有共享最终决策权，避免一个任务覆盖另一个任务。发布 Agent 也不具备直接生产执行权限。

## 结构化上下文

Agent 间只传递以下引用和摘要：

- 实验编号；
- 数据模式与授权状态；
- 数据/模型/策略版本；
- 产物 URI 与 SHA-256；
- 指标 Schema 和样本充分性；
- 风险信号与证据等级；
- 审批状态和回滚目标。

真实数据内容不通过自由文本在 Agent 间复制；生产版优先传递受控 URI、摘要和哈希。

## 阿里云官方用云 Skills 接入计划

指南 FAQ 对官方用云 Skills 提出要求，而初赛允许以方案设计为主。当前离线代码不调用云端，也不虚构具体 Skill 名称或版本。复赛接入时：

1. 从 `skills.aliyun.com` 当期可用清单选择与对象存储、日志查询、配置读取或运行观测相匹配的官方 Skill；
2. 在 `configs/skills.json` 中记录准确名称、版本、权限和费用边界；
3. 通过 `tool_adapter_contract.json` 传入实验编号、输入哈希和只读/干跑标记；
4. 默认最小权限，禁止在评测 Skill 中携带生产写权限；
5. 把调用版本、TraceId、错误和费用假设写入证据链；
6. 云 Skill 不可用时保持稳定基线，状态标记为不可验证。

该接入点不改变分类、推荐、门禁和报告 Schema，只替换连接层。

## 迁移验收条件

- 六个 Agent Identity 均可被运行环境识别；
- 同一次实验的分类与推荐输出可通过 TraceId 关联；
- Skill 输入输出与当前 JSON 契约一致；
- 失败、超时和权限拒绝均可回放；
- 高风险调用必须经过人工审批；
- README 中一条命令或等价部署步骤可复现实验闭环。
