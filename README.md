# SparseRec Infra

[![Tests](https://github.com/kohinatamika68-prog/SparseRec-Infra/actions/workflows/tests.yml/badge.svg)](https://github.com/kohinatamika68-prog/SparseRec-Infra/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)
[![License](https://img.shields.io/badge/License-Apache--2.0-4C8BF5)](LICENSE)

**稀疏反馈推荐治理基座｜GOAI 新智基座 · Agent Infra 初赛代码附件**

> 本仓库是可复现的本地原型。默认数据、预测、排序、指标、5% 灰度分配和回滚动作均为模拟演示，不代表真实生产效果，也不会连接或修改真实流量。

## 项目解决什么问题

电商推荐模型经常同时承担用户分类与商品推荐任务。在行为反馈稀疏、延迟且带有曝光偏置时，一个共享图表示候选可能让“用户生命周期分类”变好，却让新用户、长尾商品或复购场景的推荐效果退化。如果团队只看一个总体分数，这类跨任务风险很容易混进发布流程。

SparseRec Infra 把模型更新变成一条可检查的证据链：

1. 校验反馈快照和数据边界；
2. 独立评测生命周期分类；
3. 独立评测总体、新用户、长尾与复购推荐；
4. 输出多任务负迁移的**风险信号**，不把相关性包装成因果结论；
5. 阻断整体替换，仅为分类模块生成模拟 5% 灰度计划；
6. 保存 Trace、策略、审批边界、回滚计划、报告和产物哈希。

## 六个 Agent

| Agent | 主要职责 | 不能做什么 |
|---|---|---|
| FeedbackQualityAgent | 稀疏反馈分析、数据模式校验 | 不审批发布 |
| LifecycleClassificationAgent | 分类 Macro-F1、分类别指标与混淆矩阵 | 不用分类提分替代整体判断 |
| RecommendationAgent | Recall/NDCG/HitRate/Coverage 及分群评测 | 不修改生产流量 |
| CrossTaskEvaluationAgent | 跨任务风险筛查 | 不作因果证明 |
| ReleaseGovernanceAgent | 门禁、5% 灰度与回滚计划 | 不绕过人工审批 |
| KnowledgeEvidenceAgent | Trace、SQLite 实验记录与哈希证据 | 不存储未授权数据或密钥 |

完整 Identity 清单见 [docs/04_Agent_Identity清单.md](docs/04_Agent_Identity清单.md)，机器可读版本见 [configs/agent_identities.json](configs/agent_identities.json)。

## 立即运行

环境：Python 3.10 或更高版本；运行时仅使用 Python 标准库。

```powershell
cd SparseRec-Infra
python -m unittest discover -s tests -v
python -m sparserec_infra demo `
  --scenario negative-transfer `
  --seed 20260730 `
  --out evidence/demo_negative_transfer
python -m sparserec_infra verify `
  --run evidence/demo_negative_transfer
```

也可在 PowerShell 中运行：

```powershell
.\scripts\run_demo.ps1
```

演示应验证的是**决策关系**，不是宣传某个固定数字：

- 候选分类 Macro-F1 高于稳定基线；
- 至少一个受保护推荐分群低于稳定基线；
- 整体联合发布被阻断；
- 推荐模块保持稳定基线；
- 分类模块只获得“模拟 5% 灰度计划”资格；
- 所有产物可通过 SHA-256 清单校验。

## 生成的运行证据

本提交包已实际运行 11 项自动化测试、主场景和安全对照场景。结果汇总见 [VERIFICATION_REPORT.md](VERIFICATION_REPORT.md)。

| 产物 | 作用 |
|---|---|
| `synthetic_bundle.json` | 带随机种子与边界声明的模拟稀疏反馈、预测和排序 |
| `evaluation.json` | 分类、推荐、分群和样本充分性结果 |
| `negative_transfer_risk.json` | 风险信号、证据等级、受损分群与因果边界 |
| `gate_decision.json` | 整体阻断、组件级发布决定和人工审批要求 |
| `canary_plan.json` | 稳定哈希生成的模拟 5% 灰度名单 |
| `rollback_plan.json` | 触发条件、稳定版本和回滚步骤 |
| `trace.ndjson` | 六个 Agent 和核心 Skill 的结构化执行轨迹 |
| `shared_state.json` | 多 Agent 共享状态快照 |
| `experiments.db` | 幂等写入的本地实验知识记录 |
| `demo_report.md` | 可直接讲解的中文运行报告 |
| `artifact_manifest.json` | 产物大小及 SHA-256 完整性清单 |

实际证据目录：

- `evidence/demo_negative_transfer/`：分类改善、推荐分群退化并触发整体阻断；
- `evidence/demo_safe/`：无推荐退化时通过联合模拟灰度，验证不会固定误报；
- `evidence/test_results.txt`：11 项测试全部通过。

## AgentTeams、Skill 与工具接入边界

- 方案以 AgentTeams 为协同设计基点；本仓库提供可本地复现的角色、共享状态、任务流转和 Trace 参考实现，但**不声称已经部署 AgentTeams 服务**。
- 六个核心 Skill 已在代码和 [configs/skills.json](configs/skills.json) 中定义。
- 本地原型未启动 MCP Server，提供了稳定的 [configs/tool_adapter_contract.json](configs/tool_adapter_contract.json) 等价集成契约。
- 本地原型未实现知识库 RAG；按指南要求实现了 Agent 实验记忆、共享状态和轨迹可观测三项替代能力。
- 阿里云官方用云 Skills 的接入点和迁移步骤见 [docs/05_AgentTeams映射.md](docs/05_AgentTeams映射.md)。当前离线演示不调用云 API，也不需要密钥。

## 目录

```text
SparseRec-Infra/
├─ configs/               # 策略、Identity、Skill 和工具契约
├─ docs/                  # 初赛文案、技术材料、合规与演示脚本
├─ evidence/              # 运行生成的模拟证据
├─ scripts/               # Windows 一键演示脚本
├─ sparserec_infra/       # 核心代码
├─ tests/                 # 标准库 unittest 测试
├─ LICENSE
├─ pyproject.toml
└─ README.md
```

## 真实性与开放范围

代码真实实现了确定性数据生成、指标计算、分群评测、风险筛查、门禁、稳定灰度分桶、回滚计划、Trace、SQLite 记录和哈希验证。模拟部分包括所有用户/商品/反馈、模型输出、指标、流量分配和回滚动作。项目不包含真实客户数据、在线 A/B 测试、工业级图神经网络训练、真实流量切换或已完成的企业安全审批。

代码以 Apache-2.0 许可证开放。参赛披露与后续计划见 [docs/10_开源合规与真实性声明.md](docs/10_开源合规与真实性声明.md)。
