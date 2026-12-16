# 忆桥 MemoryBridge 产品需求文档

| 项目 | 内容 |
| --- | --- |
| 产品名 | 忆桥 MemoryBridge（`membridge`） |
| 文档版本 | v2.0（当前实现基线） |
| 日期 | 2026-12-16 |
| 状态 | 已实现（0.4.1） |
| 关联文档 | [架构概览](../架构/MemoryBridge-架构概览.md)、[ADR](../架构/MemoryBridge-ADR架构决策文档.md)、[实现说明](../设计/MemoryBridge-实现说明.md) |

## 1. 产品定位

忆桥是一个**自部署的 Agent 身份 / 记忆 / 文档 / 技能同步器**。任何支持 MCP 的客户端连接同一个 Hub，在新会话里先执行 `agent_bootstrap`，就能取回同一份人格、全局指令、项目上下文、记忆、文档和技能。

当前实现是一个单用户、自部署、中心 SQLite 的系统：

- 本地 MCP stdio proxy 连接远程 HTTP Hub，或直接使用本地 SQLite。
- AI 客户端通过 MCP 主动写入；Web 控制台也能新建、编辑、删除。
- 不调用服务端 LLM 做记忆抽取；服务端负责校验、作用域、检索、审计与存储。

## 2. 用户与场景

**主用户**：在多台设备上使用 Claude Code、Cursor、DSH 等 agent 的个人开发者。

| 场景 | 用户目标 | 系统能力 |
| --- | --- | --- |
| S1 新会话恢复身份 | 不重复交代语气、称呼和边界 | `agent_bootstrap` 返回 identity、directives、project 与上下文 |
| S2 项目隔离 | 不同项目的决策不互相污染 | project/global scope、project key、`scope=all` 显式跨项目 |
| S3 跨会话记忆 | 关键结论可被检索、修正和回滚 | 记忆写入/搜索/列表、版本历史、`as_of`、归档恢复 |
| S4 文档与技能 | 长篇文档按需读，技能可执行 | `doc_*` 与 `skill_*` 工具、文件夹技能、UI 编辑 |
| S5 人工修正 | AI 写错时能在控制台直接改 | 可编辑 Web 控制台、项目筛选、审计记录 |
| S6 多设备接入 | 一台服务、多台设备 | Hub + 本地 proxy + 账号会话/API token |

## 3. 功能需求

### F1 身份、上下文与项目

| ID | 需求 | 验收 |
| --- | --- | --- |
| FR-101 | 维护单行 Identity：name、persona、style、boundaries、version；`identity_update` 可修改并递增版本 | identity 读写与上下文失效测试 |
| FR-102 | `agent_bootstrap` 是每个会话的入口，返回 identity、global/project directives、项目、上下文记忆、`context_version`；可选 `projects`、`map`、`policy` 段 | bootstrap/Gate/预算测试 |
| FR-103 | 未 bootstrap 的记忆/文档/技能调用返回 `BOOTSTRAP_REQUIRED`；identity/directives/project 变化后旧 context 返回 `CONTEXT_STALE` | Gate 与 context 失效测试 |
| FR-104 | 支持 global/project 两种 directive，按优先级注入 | directive 测试 |
| FR-105 | 项目由 `.membridge-project.json`、git remote 或目录 basename 建立稳定 key；支持项目列表、详情、上下文和软删除 | 项目 key、隔离、软删除测试 |

### F2 记忆

| ID | 需求 | 验收 |
| --- | --- | --- |
| FR-201 | 记忆类型为 fact / preference / decision / lesson / procedure / reference；写入直接进入 active，无候选/审批队列 | memory_write/memory_add 测试 |
| FR-202 | 每条记忆有 topic、scope、confidence、importance、pinned、source、evidence/conditions/rationale 等字段；同一 topic/scope 的写入更新同一条并递增版本 | 写入 upsert、版本与字段测试 |
| FR-203 | 支持 global/project 隔离；默认 scope=auto 检索当前项目 + global；scope=project/global/all 显式指定 | 跨项目隔离测试 |
| FR-204 | 支持记忆搜索、分页列表、详情、历史、回滚、归档、恢复、反馈、统计、目录和备份 | search/list/history/revert/archive/restore/stats/backup 测试 |
| FR-205 | 记录 content_hash 做同文本去重；写入前做提示注入文本清洗；相似记忆可作为提示返回 | 写入与清洗测试 |
| FR-206 | 支持 `as_of` 时间点查询、`min_score`、`strength`、`detail=compact/full`、`related` 相关记忆 | 检索与紧凑上下文测试 |
| FR-207 | 支持每日自动遗忘归档（pinned 与 decision/lesson/preference 永不自动归档）与自动 SQLite 备份 | 遗忘/备份测试 |

### F3 文档

| ID | 需求 | 验收 |
| --- | --- | --- |
| FR-301 | 以 Markdown 文档保存长内容，支持 add（按 path upsert）、search、list、read、delete | doc 全流程测试 |
| FR-302 | 文档按 global/project 作用域隔离；列表返回 160 字预览；搜索返回 snippet，全文按需读取 | 文档作用域与检索测试 |
| FR-303 | 文档列表支持 `limit/offset` 与 `total/has_more` 分页 | 分页测试 |

### F4 技能

| ID | 需求 | 验收 |
| --- | --- | --- |
| FR-401 | 技能是文件夹包：`SKILL.md` 加 scripts/references/assets 等文件；支持创建、安装、列表、读取、单文件保存/删除、整包删除 | 技能测试与路径安全测试 |
| FR-402 | 技能默认全局，可用 project_id 限定项目；记录 status、文件数、触发条件与描述 | 技能作用域测试 |
| FR-403 | 技能列表支持 `limit/offset` 与 `total/has_more` 分页 | 分页测试 |

### F5 检索与上下文预算

| ID | 需求 | 验收 |
| --- | --- | --- |
| FR-501 | SQLite FTS5/BM25 与可选语义向量融合；无本地模型时使用确定性 hash 向量；按 salience（时效/使用/类型/重要度/置信度）调制分数 | retrieval 测试与 `status.embedder` |
| FR-502 | 支持 OpenAI 兼容 embedding HTTP 端点或 model2vec 本地模型；provider 可配置为 auto/hash/http/model2vec | 检索配置与回退测试 |
| FR-503 | bootstrap 按条数（默认 12、上限 50）与字符预算（默认 3000/scope）注入；`include=["projects"]` 才返回项目索引 | bootstrap 预算测试 |
| FR-504 | `memory_search` 支持 `k`、`offset`、`as_of`、`min_score`、`detail`；返回总量与分页信息 | 检索分页与字段测试 |

### F6 MCP、CLI 与数据交换

| ID | 需求 | 验收 |
| --- | --- | --- |
| FR-601 | MCP stdio 服务：initialize、tools/list、tools/call、资源 `memory://identity`、prompt `recall_for_task` | MCP 协议与 Gate 测试 |
| FR-602 | 工具覆盖 bootstrap、identity、memory、memory 历史/备份/维护、document、skill、project、audit、status 等；错误返回 `isError` 与 `structuredContent.code` | MCP 工具测试 |
| FR-603 | 支持本地模式和远程模式（`serve --remote`）；远程模式由本地 proxy 把同名方法转发到 Hub | 远程服务与 MCP proxy 测试 |
| FR-604 | CLI 提供 init/seed/status/bootstrap/serve/hub/user/persona/directive/write/remember/search/forget/update/docs/skills/export/import | CLI 冒烟与测试 |
| FR-605 | 导出 JSON 包含 identity、projects、directives、memories、documents、skills 与技能文件；导入保持兼容格式 | 导出导入测试 |

### F7 Web 控制台

| ID | 需求 | 验收 |
| --- | --- | --- |
| FR-701 | 账号登录/改密/改用户名；会话 Cookie HttpOnly、SameSite=Lax；登录失败限速 | auth 与 WebUI 测试 |
| FR-702 | 概览、记忆、文档、技能、身份、活动、连接七个视图；支持记忆/文档/技能/身份的创建、编辑、删除 | WebUI 与功能测试 |
| FR-703 | 列表与搜索按 20 条分页，滚动到底或点“加载更多”追加；活动支持动作前缀过滤；概览只取最近 3 条写入 | 分页测试、无头浏览器验证 |
| FR-704 | CodeMirror 在第一次打开文档/技能编辑器时按需加载；文档、API、活动不缓存，静态资源缓存 24 小时 | WebUI 缓存与懒加载测试 |
| FR-705 | 支持 MCP 配置片段、API token 创建/撤销、JSON 导出、健康检查、项目筛选、明暗主题 | WebUI 测试 |

### F8 审计与运维

| ID | 需求 | 验收 |
| --- | --- | --- |
| FR-801 | 所有写入、身份变更、项目变更、备份等进入 audit_log；`audit_list` 支持 limit/offset/prefixes | 审计与活动测试 |
| FR-802 | `/health` 返回服务名与版本；`/status` 返回计数、身份、embedder、备份信息 | WebUI 与状态测试 |
| FR-803 | SQLite 在线备份；默认保留 14 份；bootstrap 每 24 小时自动维护/备份；支持 `MEMBRIDGE_BACKUP_DIR` 与 `MEMBRIDGE_BACKUP_KEEP` | 备份/保留测试 |
| FR-804 | Hub 支持 `/login`、`/logout`、`/me`、`/password`、`/account/username`、`/tokens`、`/tokens/{id}`、`/export`、`/rpc`、`/health`、静态资源与 WebUI | WebUI/远程测试 |

### F9 安全

| ID | 需求 | 验收 |
| --- | --- | --- |
| FR-901 | 密码使用 PBKDF2-HMAC-SHA256（随机盐）；密码最小长度 8；重置密码会失效旧会话 | auth 测试 |
| FR-902 | MCP 使用每用户 API token（`mb_` 前缀、只存哈希）或兼容静态 `MEMBRIDGE_TOKEN`；支持 token 撤销 | auth/remote 测试 |
| FR-903 | 安全响应头：CSP、nosniff、X-Frame-Options、Referrer-Policy、Permissions-Policy；HTTPS 反向代理下 HSTS | WebUI/响应头测试 |
| FR-904 | 静态资源与技能路径做路径穿越校验；请求体大小、方法、参数做校验 | 路径安全与 API 测试 |
| FR-905 | 公开部署由反向代理终止 TLS；支持 `MEMBRIDGE_COOKIE_SECURE`、`MEMBRIDGE_TRUST_PROXY`、`MEMBRIDGE_ADMIN_PASSWORD` | 部署文档与配置示例 |

## 4. 非功能需求

| ID | 需求 | 验收 |
| --- | --- | --- |
| NFR-1 | Python 3.11+ 标准库 + SQLite；不依赖第三方运行时包；可选 embedding 是显式选项 | 干净安装与测试 |
| NFR-2 | SQLite WAL、foreign keys；单文件数据库；技能文件与数据库分目录存放 | 数据模型与迁移测试 |
| NFR-3 | 75 个测试覆盖核心路径；GitHub Actions 在 Python 3.11–3.13 跑测试、Ruff、构建和 Docker | CI、测试与构建记录 |
| NFR-4 | UI 无 Node 构建、无外部 CDN；单页 HTML/CSS/JS；支持明暗主题 | WebUI 测试与浏览器验证 |
| NFR-5 | 首屏按需加载；列表分页；bootstrap 默认上下文约 1.5k token；静态资源可缓存 | 性能验证与无头浏览器验证 |
| NFR-6 | 代码可读、参数校验明确、错误可定位；变更记录与审计保留 | 代码评审、审计文档与测试 |

## 5. 验收基线

- `python -X utf8 -m unittest discover -s tests -v`：75 个测试通过。
- `ruff check .` 通过；`python -m build` 产出 wheel/sdist；Docker 镜像可构建并通过 `/health`。
- 无头 Chrome 验证分页与按需加载；线上 /health 返回 0.4.1。
- 详细结果见 [验收与审计记录](../验收/MemoryBridge-验收与审计记录-2026-12-16.md)。

## 6. 版本范围边界

当前版本定位为单用户、自部署、中心 SQLite 的 MCP 记忆服务。以下能力不属于当前版本范围：

- 多租户、团队 Space/ACL、SSO；
- 端到端加密；
- 服务端 LLM 抽取、候选/审批队列；
- 离线 op log / CRDT 合并、跨设备冲突队列；
- 外部 PostgreSQL/pgvector、Redis、对象存储或图数据库；
- 原生 HTTP MCP（当前远程模式是本地 stdio proxy 连接 Hub）。

这些边界不改变上述已实现需求；当前文档、测试和实现以本版本为准。
