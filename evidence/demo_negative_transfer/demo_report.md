# SparseRec Infra 本地演示报告

> **模拟演示 - 不是生产结果。** 本报告中的用户、商品、反馈、预测、排序、指标和 5% 流量分配均由本地代码生成。

## 运行身份

- 实验编号：`demo-negative-transfer-20260730`
- 数据模式：`synthetic`
- 场景：`negative-transfer`
- 随机种子：`20260730`
- 输入 SHA-256：`1bf9c5812198be238550d6fec463bf3d0e1a87351f8f8329bbc4bfc399a1100e`

## 分类任务

- 稳定基线 Macro-F1：`0.670766`
- 候选版本 Macro-F1：`0.781858`
- 变化：`0.111092`

## 推荐任务（Recall@K）

| 分群 | 样本数 | 稳定基线 | 候选版本 |
|---|---:|---:|---:|
| overall | 180 | 0.855556 | 0.5 |
| new_user | 109 | 0.844037 | 0.458716 |
| long_tail | 126 | 0.833333 | 0.444444 |
| repurchase | 38 | 0.842105 | 0.394737 |

## 治理结论

- 负迁移风险信号：`True`；证据等级：`screening`。
- 因果结论：`False`。当前结果只支持筛查信号，需要任务级消融实验进一步验证。
- 整体发布：`BLOCKED`。
- 分类模块：`APPROVED_FOR_SIMULATED_5_PERCENT_CANARY`。
- 推荐模块：`FROZEN_BASELINE`。
- 下一步：`CLASSIFIER_ONLY_5_PERCENT_CANARY`。
- 模拟灰度分配：8 / 180 个演示用户。

真实生产执行仍需完成数据授权、框架接入、模型验证、安全评审、人工审批和在线监控；本原型不会连接或修改真实流量。
