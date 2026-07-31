# Demo 讲稿与视频分镜

初赛不要求视频。本脚本用于现场演示或复赛视频准备，建议 4 分钟左右。

## 画面固定标识

全程在右上角显示：

> 模拟演示｜非生产数据｜不操作真实流量

## 0:00-0:25 问题

画面：项目名和一句话。

讲稿：

“SparseRec Infra 解决的是推荐团队常见但容易被总体指标掩盖的问题：同一个图模型让用户生命周期分类变好，却可能让新用户、长尾商品和复购推荐变差。我们不再问模型总分高不高，而是问谁受益、谁受损、能否安全发布。”

## 0:25-0:55 输入与边界

画面：打开 `synthetic_bundle.json` 的顶部。

讲稿：

“当前输入由固定随机种子生成，明确标记 synthetic 和 production_claim=false。它包含用户、商品、曝光、点击、购买以及两个版本的模拟输出。代码真实计算指标，但这些数据和数字不是生产成绩。”

## 0:55-1:30 六 Agent 协同

画面：展示 Agent 拓扑和 `configs/agent_identities.json`。

讲稿：

“六个 Agent 分别负责反馈、分类、推荐、跨任务评测、发布治理和知识沉淀。分类与推荐独立评测，跨任务 Agent 只能汇总证据，发布 Agent 只生成计划，真实动作必须人工审批。”

## 1:30-2:10 运行

画面：终端执行：

```powershell
python -m sparserec_infra demo `
  --scenario negative-transfer `
  --seed 20260730 `
  --out evidence/demo_negative_transfer
```

讲稿：

“同一候选、同一切分下，系统计算分类 Macro-F1，以及总体、新用户、长尾、复购的 Recall、NDCG、命中率和覆盖率。分群样本不足时不会自动通过，而是标记不可验证。”

## 2:10-2:50 负迁移与门禁

画面：并排打开 `negative_transfer_risk.json` 与 `gate_decision.json`。

讲稿：

“这里出现的是 screening 风险信号，不是因果证明。因为分类改善而关键推荐分群退化，整体替换被阻断。推荐继续使用稳定基线，只有分类模块获得模拟 5% 灰度计划。”

## 2:50-3:20 灰度与回滚

画面：`canary_plan.json` 和 `rollback_plan.json`。

讲稿：

“5% 名单由稳定哈希生成，重复运行不会随意漂移。当前只生成计划，不触碰真实流量。缺少审批、Trace，或关键指标越界，都会停止扩量并恢复稳定版本。”

## 3:20-3:50 证据沉淀

画面：`trace.ndjson`、`experiments.db`、`artifact_manifest.json`。

讲稿：

“每个 Agent 和 Skill 都留下 Trace，实验结果幂等写入本地知识库，所有产物都有 SHA-256。下一次实验可以追溯数据、策略、门禁理由和失败分群。”

## 3:50-4:05 收束

讲稿：

“SparseRec Infra 不是替团队拍板，而是把推荐模型更新变成可协作、可验证、可审批、可回滚、可复用的 Agent Infra。”
