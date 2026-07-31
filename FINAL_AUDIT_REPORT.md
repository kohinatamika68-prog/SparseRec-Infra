# SparseRec Infra 最终要求审计

审计模式：参赛指南约束下的变更后复审  
权威来源：用户当前指令 > 35 页《新智基座｜Agent Infra 参赛指南》> 实际运行证据 > 项目文档

## 总体结论

- **非 PPT 代码与材料包：`PROMOTE`。**
- **整体官网提交状态：`HOLD`。**

`HOLD` 不是代码失败，而是仍有两项不能由本地文件代替的外部动作：

1. 参赛者本人填写姓名、国家/地区、手机号、邮箱和团队成员信息；
2. 向官方确认阿里云官方用云 Skills 在初赛阶段到底是“推荐”还是硬性要求，并按最新要求提供平台证据。

## 状态统计

| 状态 | 数量 |
|---|---:|
| compliant | 14 |
| partial | 2 |
| noncompliant | 0 |
| unverifiable | 1 |
| not_applicable | 2 |

初赛视频和公开仓库均未被指南列为初赛必交，记为 `not_applicable`；本包主动提供代码 ZIP、许可证和视频分镜作为增强材料。

## 原子要求与证据

| ID | 来源 | 要求 | 状态 | 紧密证据 |
|---|---|---|---|---|
| M-01 | 指南第 7 页 | 作品简介 500 字以内 | compliant | `docs/01_作品简介_500字内.md`；正文 408 个非空白字符 |
| M-02 | 用户指令；指南第 7 页可选项 | 提交一部分重要代码 | compliant | `sparserec_infra/`、`tests/` |
| M-03 | 指南第 7 页 | 代码含入口、依赖、配置、样例输入输出和运行证据 | compliant | README、pyproject、configs、两个 evidence 场景、测试日志 |
| M-04 | 指南第 1、10、16 页 | 至少 3 个不同职能 Agent | compliant | 6 个 Agent；`configs/agent_identities.json` |
| M-05 | 指南第 10、14、17 页 | AgentTeams 为协同设计基点 | compliant | `docs/05_AgentTeams映射.md`；角色、任务、上下文和状态映射 |
| M-06 | 指南第 10、20-21 页 | Agent Identity 清单 | compliant | `docs/04_Agent_Identity清单.md` |
| M-07 | 指南第 11、17、21-22 页 | Skill 必选并披露完整字段 | compliant | `configs/skills.json`、`docs/06_Skill清单.md` |
| M-08 | 指南第 10-11 页 | 任务输入到经验沉淀的完整闭环 | compliant | `sparserec_infra/workflow.py`、Trace、共享状态、SQLite |
| M-09 | 指南第 12 页 | 未使用 MCP 时提供等价工具契约 | compliant | `configs/tool_adapter_contract.json` |
| M-10 | 指南第 13 页 | 未使用知识库 RAG 时，在其余三项中至少实现两项 | compliant | 实验记忆、共享状态、轨迹可观测共 3 项 |
| M-11 | 指南第 11、16-18 页 | 高风险动作具备审批、回滚和审计边界 | compliant | gate、canary、rollback、trace；真实执行强制人工审批 |
| M-12 | 指南第 15-16 页 | 披露协议、依赖、API、模型、数据、复现、部署和维护 | compliant | LICENSE、`docs/10_开源合规与真实性声明.md` |
| M-13 | 指南第 17-18 页 | 提供可运行、可验证工程证据 | compliant | 11/11 测试通过；双场景均通过 10 项哈希验证 |
| M-14 | 指南第 18 页 | 不伪造数据和结果 | compliant | 全产物标记 synthetic/production_claim=false；因果声明 false |
| M-15 | 指南第 14-15、19 页 | 阿里云官方用云 Skills | partial | 工具表写“推荐”，FAQ 写“并使用”；当前仅有接入计划，无真实调用 |
| M-16 | 指南第 4 页 | 报名人和团队身份联系方式 | partial | `docs/11_报名信息_需本人填写.md`；私人字段尚未由本人填写 |
| M-17 | 指南第 3-4 页 | 官网上传入口、确切截止年份/时刻、大小和命名 | unverifiable | 指南只给 7.16-8.16 和“官网统一报名”，未给上述细节 |
| N-01 | 指南第 7-8 页 | 初赛视频 | not_applicable | 视频属于后续阶段；本包仅提供分镜 |
| N-02 | 指南第 7 页 | 初赛公开代码仓库 | not_applicable | 初赛代码可用仓库链接或压缩包，且为可选 |

## 实际测试证据

- Python 3.12.13；
- `11/11` 自动化测试通过；
- 主场景：分类 Macro-F1 `+0.111092`，三个推荐保护分群退化，整体发布 `BLOCKED`；
- 安全对照：风险信号 `false`，整体进入模拟联合灰度；
- 两个场景的 10 个运行产物均通过 SHA-256 校验；
- 详细证据见 `VERIFICATION_REPORT.md`。

## 交付决定

代码和文档可以重新打包提交。不得在对外材料中把本地参考运行器写成已部署 AgentTeams，也不得把模拟指标写成生产收益。

整体报名在以下停止条件解除前保持 `HOLD`：

- 私人报名字段由参赛者本人确认；
- 官方平台最新上传要求已核对；
- 若官方确认用云 Skills 为初赛硬门槛，补充真实 Skill 名称、版本、调用截图/Trace 或平台链接。
