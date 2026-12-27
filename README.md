# SparseRec Infra

[![Tests](https://github.com/kohinatamika68-prog/SparseRec-Infra/actions/workflows/tests.yml/badge.svg)](https://github.com/kohinatamika68-prog/SparseRec-Infra/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)
[![License](https://img.shields.io/badge/License-Apache--2.0-4C8BF5)](LICENSE)

当用户分类更准确时，推荐效果也会变好吗？SparseRec Infra 分别评估用户生命周期分类和商品推荐，检查新用户、长尾商品与复购场景中的推荐质量，并据此生成灰度发布与回滚计划。

## 两个模拟场景

| 场景 | 评测结果 | 发布决策 |
| --- | --- | --- |
| [负迁移风险](evidence/demo_negative_transfer/demo_report.md) | 分类 Macro-F1 从 0.671 升到 0.782，整体 Recall@K 从 0.856 降到 0.500 | 阻止整体替换，仅为分类模块生成 5% 灰度计划 |
| [安全对照](evidence/demo_safe/demo_report.md) | 推荐质量未出现退化 | 生成联合灰度计划 |

数据、模型输出和流量分配均在本地模拟。分群指标用于筛查风险。

## 本地运行

在仓库根目录使用 Python 3.10 或更高版本，仅需标准库。

```bash
python -m unittest discover -s tests -v
python -m sparserec_infra demo --scenario negative-transfer --seed 20260730 --out evidence/tmp/negative-transfer
python -m sparserec_infra demo --scenario safe --seed 20260730 --out evidence/tmp/safe
python -m sparserec_infra verify --run evidence/tmp/negative-transfer
python -m sparserec_infra verify --run evidence/tmp/safe
```

每次运行都会生成 `demo_report.md`。查看 `evaluation.json` 可比较各分群指标，`gate_decision.json` 记录发布决策，`canary_plan.json` 和 `rollback_plan.json` 分别给出灰度与回滚计划。

## 实现与测试

- [核心实现](sparserec_infra/) · [测试用例](tests/) · [验证报告](VERIFICATION_REPORT.md)
- [六个 Agent 的职责](docs/04_Agent_Identity清单.md) · [技能配置](configs/skills.json) · [工具接口](configs/tool_adapter_contract.json)

## 项目背景

本项目源于 GOAI 新智基座 Agent Infra 初赛，采用 [Apache-2.0](LICENSE) 许可。详见[参赛材料](SUBMISSION_MANIFEST.md)和[开源说明](docs/10_开源合规与真实性声明.md)。
