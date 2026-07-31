# SparseRec Infra 非 PPT 提交物清单

## 官网可复制内容

- `docs/01_作品简介_500字内.md`
- `docs/11_报名信息_需本人填写.md`

## 评委阅读材料

- `README.md`
- `docs/02_项目一页纸.md`
- `docs/03_技术方案.md`
- `docs/04_Agent_Identity清单.md`
- `docs/05_AgentTeams映射.md`
- `docs/06_Skill清单.md`
- `docs/07_MCP_RAG与可观测说明.md`
- `docs/10_开源合规与真实性声明.md`

## 可运行代码

- `sparserec_infra/metrics.py`
- `sparserec_infra/synthetic.py`
- `sparserec_infra/governance.py`
- `sparserec_infra/evidence.py`
- `sparserec_infra/workflow.py`
- `sparserec_infra/cli.py`

## 配置与契约

- `configs/release_policy.example.json`
- `configs/agent_identities.json`
- `configs/skills.json`
- `configs/tool_adapter_contract.json`

## 验证

- `tests/`
- `scripts/run_demo.ps1`
- `docs/08_安装运行与样例说明.md`
- `docs/09_Demo讲稿与视频分镜.md`
- `docs/12_官方要求合规矩阵.md`
- `docs/13_提交检查清单.md`
- `docs/14_第三方依赖清单.md`
- `FINAL_AUDIT_REPORT.md`
- `VERIFICATION_REPORT.md`

## 开源

- `LICENSE`
- `pyproject.toml`

## 已生成运行证据

- `evidence/test_results.txt`：11 项自动化测试全部通过。
- `evidence/demo_negative_transfer/`：主故事样例输入输出、Trace、报告、SQLite 记录和完整性清单。
- `evidence/demo_safe/`：安全对照场景，用于证明门禁不会一律阻断。
- `VERIFICATION_REPORT.md`：实际运行环境、指标关系、哈希验证和残余边界。
