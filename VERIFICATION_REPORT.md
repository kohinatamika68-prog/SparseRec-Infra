# SparseRec Infra 实际运行验证报告

验证日期：2026-07-30（Asia/Shanghai）

> 本报告记录本地代码的实际执行结果。全部用户、商品、反馈、预测、排序、指标、灰度名单和回滚动作仍为模拟演示，不代表生产效果。

## 1. 环境

- Python：3.12.13
- 运行时依赖：Python 标准库
- 主场景：`negative-transfer`
- 对照场景：`safe`
- 随机种子：`20260730`
- 发布策略：`configs/release_policy.example.json`
- 策略 SHA-256：`5da204e403db6bc48a277687c1d4d9f73a66dc06dc155731b1c2edf4a99f3efd`
- 工作流 SHA-256：`32b5372f8e45998692a1907585a4ffa2f3adfba2751f7761ddcd9ac61aad5c89`

## 2. 自动化测试

执行：

```powershell
python -m unittest discover -s tests -v
```

结果：`11/11` 通过，完整输出位于 `evidence/test_results.txt`。

覆盖内容：

- 分类 Macro-F1 和混淆矩阵；
- 推荐 Top-K 指标；
- 小样本 `UNVERIFIABLE`；
- 固定种子复现；
- 负迁移风险信号；
- 联合发布阻断和仅分类灰度；
- 安全场景不误报；
- 稳定灰度分桶；
- 模拟/生产边界；
- 实验记录幂等；
- 产物篡改检测。

## 3. 主场景：negative-transfer

执行：

```powershell
python -m sparserec_infra demo `
  --scenario negative-transfer `
  --seed 20260730 `
  --out evidence/demo_negative_transfer
```

### 分类任务

| 指标 | 稳定基线 | 候选版本 | 变化 |
|---|---:|---:|---:|
| Macro-F1 | 0.670766 | 0.781858 | +0.111092 |

### 推荐任务

| 分群 | 样本数 | 基线 Recall@5 | 候选 Recall@5 | 变化 |
|---|---:|---:|---:|---:|
| Overall | 180 | 0.855556 | 0.500000 | -0.355556 |
| 新用户 | 109 | 0.844037 | 0.458716 | -0.385321 |
| 长尾商品 | 126 | 0.833333 | 0.444444 | -0.388889 |
| 复购 | 38 | 0.842105 | 0.394737 | -0.447368 |

### 治理结果

- 风险信号：`true`
- 证据等级：`screening`
- 因果声明：`false`
- 受损分群：`new_user`、`long_tail`、`repurchase`
- 整体发布：`BLOCKED`
- 分类模块：`APPROVED_FOR_SIMULATED_5_PERCENT_CANARY`
- 推荐模块：`FROZEN_BASELINE`
- 模拟灰度：180 个演示用户中稳定分配 8 个
- 灰度状态：`PLAN_ONLY`

这证明代码实际执行了“分类改善但推荐退化时阻断整体替换”的主故事；不证明真实业务中的因果负迁移。

## 4. 安全对照：safe

执行：

```powershell
python -m sparserec_infra demo `
  --scenario safe `
  --seed 20260730 `
  --out evidence/demo_safe
```

结果：

- 分类 Macro-F1 变化：`+0.123496`
- 新用户 Recall@5 变化：`+0.036697`
- 长尾商品 Recall@5 变化：`+0.047619`
- 复购 Recall@5 变化：`0`
- 风险信号：`false`
- 整体发布：`APPROVED_FOR_CANARY`
- 下一步：`JOINT_5_PERCENT_CANARY`

该对照表明门禁不是固定返回阻断，而是根据评测关系产生不同决定。

## 5. 产物完整性

两个场景均生成 10 个受 SHA-256 清单保护的运行产物，内置验证结果均为：

```json
{
  "checked": 10,
  "errors": [],
  "ok": true
}
```

主场景的关键输入哈希：

- `synthetic_bundle.json`：`1bf9c5812198be238550d6fec463bf3d0e1a87351f8f8329bbc4bfc399a1100e`
- `evaluation.json`：`e1b22b6cf2f56301fb8e88f7680b6603c0f730c32d225eb42299d67ac6c2d316`
- `gate_decision.json`：`c76951e5ee7b9ab1a2da5e4cf303ecbed2b2b2bb2f2f9245a4a354a9feb537f4`
- `trace.ndjson`：`ca0641156b13f892835d0dd2e35cf0fa220369e306d459957f197e2fcbe5efc0`

## 6. 实验治理决定

依据“受保护推荐分群不得以分类提分为代价”的示例策略：

- 主候选：`REJECT` 作为整体联合发布候选；
- 分类组件：`PROMOTE` 到模拟 5% 灰度计划；
- 推荐组件：继续使用受保护稳定基线；
- 安全对照：`PROMOTE` 到联合模拟 5% 灰度计划。

## 7. 残余边界

本次验证仍未覆盖：

- 真实 AgentTeams 部署；
- 阿里云官方用云 Skills 的真实调用；
- MCP Server；
- 真实授权企业数据；
- 工业级图模型训练；
- 线上 A/B 或真实流量操作；
- 企业安全、隐私和合规审批。

这些事项不能从本地模拟结果推导为已经完成。
