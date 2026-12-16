# MemoryBridge 文档索引

更新：2026-12-16。当前版本 0.4.1，75 个测试通过。当前实现文档与代码一致；立项阶段的调研资料作为背景保留，技术选型以[架构概览](架构/MemoryBridge-架构概览.md)为准。

## 当前实现文档

| 类别 | 文档 | 用途 |
| --- | --- | --- |
| 产品 | [产品需求文档](需求/MemoryBridge-产品需求文档.md) | 当前版本的产品定位、功能/非功能需求、验收基线与范围边界 |
| 架构 | [架构概览](架构/MemoryBridge-架构概览.md) | 当前组件、数据流、数据模型、认证安全与部署 |
| 架构 | [ADR 架构决策](架构/MemoryBridge-ADR架构决策文档.md) | 当前已采纳的架构决策 |
| 设计 | [实现说明](设计/MemoryBridge-实现说明.md) | Bootstrap、写入、检索、MCP、Web、CLI 的实现细节 |
| 设计 | [检索与遗忘](设计/MemoryBridge-检索与遗忘.md) | FTS5/向量融合、salience、衰减、embedding 配置 |
| 设计 | [版本历史与备份](设计/MemoryBridge-版本历史与备份.md) | 记忆版本、as_of、回滚、归档、SQLite 备份 |
| 验收 | [验收与审计记录 2026-12-16](验收/MemoryBridge-验收与审计记录-2026-12-16.md) | 测试、无头浏览器、Docker、线上部署与开源审计评分 |
| 协作 | [AGENTS.md](../AGENTS.md) | AI/开发者协作约定与事实优先级 |
| 协作 | [CONTRIBUTING.md](../CONTRIBUTING.md) | 开发环境、测试、提交与文档约定 |
| 协作 | [SECURITY.md](../SECURITY.md) | 漏洞报告渠道与部署安全清单 |
| 遵循 | [CODE_OF_CONDUCT.md](../CODE_OF_CONDUCT.md) | 社区行为准则 |
| 发布 | [CHANGELOG.md](../CHANGELOG.md) | 版本变更记录 |

## 背景调研

| 类别 | 文档 | 用途 |
| --- | --- | --- |
| 调研 | [调研与可行性](调研/MemoryBridge-调研与可行性.md) | 2026-10 的竞品、学术脉络与可行性分析 |
| 调研 | [开源复用调研](调研/MemoryBridge-开源复用调研.md) | 2026-10 的开源项目复用评估 |

调研文档记录立项阶段的候选技术方案（例如 PostgreSQL/pgvector），不代表当前实现；当前选型以架构概览和 ADR 为准。

## 文档约定

- 当前需求、架构与设计文档只描述已落地的能力；范围边界在 PRD 第 6 节说明。
- 新增或删除文档时同步更新本索引。
- 版本、测试数量、部署方式等数字以 `python -m unittest`、`python -m build` 和验收记录为准。
- 外部资料附来源；实验结论附数据与脚本。
