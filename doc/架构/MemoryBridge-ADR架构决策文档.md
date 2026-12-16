# MemoryBridge 架构决策记录

- 版本：0.4.1（2026-12-16）
- 记录当前已落地的架构决策；更早的立项调研见 [调研记录](../调研/MemoryBridge-调研与可行性.md)。

| ADR | 决策 | 状态 |
| --- | --- | --- |
| ADR-001 | 单用户、自部署、中心 SQLite | 已采纳 |
| ADR-002 | MCP stdio proxy + HTTP Hub | 已采纳 |
| ADR-003 | AI 直接写记忆，topic upsert + audit | 已采纳 |
| ADR-004 | 项目/全局作用域与稳定项目 key | 已采纳 |
| ADR-005 | Bootstrap Gate + context_version | 已采纳 |
| ADR-006 | 记忆版本、归档/恢复与数据库备份 | 已采纳 |
| ADR-007 | 混合检索 + 可选 embedding + hash 回退 | 已采纳 |
| ADR-008 | 文档与文件夹技能 | 已采纳 |
| ADR-009 | 账号会话 + API token + 反向代理 TLS | 已采纳 |
| ADR-010 | 单文件 Web 控制台、分页与按需加载 | 已采纳 |
| ADR-011 | 中心 Hub 单点、单端口 HTTP/JSON-RPC | 已采纳 |
| ADR-012 | 当前版本范围：单用户、无多租户/op log/E2EE | 已采纳 |

## ADR-001：单用户、自部署、中心 SQLite

**背景**：使用者是同时在多台设备、多个 agent 上工作的个人开发者；数据需要可带走、可备份、可离线部署。
**决策**：使用 SQLite 单文件保存身份、记忆、文档、技能元数据、会话和审计；不引入 PostgreSQL、Redis 或对象存储。
**影响**：部署简单、零外部依赖、便于导出和备份；并发写同一记忆按最后写入生效，不提供字段级冲突合并。

## ADR-002：MCP stdio proxy + HTTP Hub

**背景**：MCP 客户端通常以 stdio 方式拉起的本地子进程；多设备需要共享同一份数据。
**决策**：客户端本地运行 `membridge serve`（stdio MCP），通过 `--remote` 把方法转发到 HTTP Hub 的 `/rpc`；也支持直接使用本地 SQLite。
**影响**：客户端无需原生 HTTP MCP；Hub 是中心单点；远程模式需要本地 proxy 和有效 token。

## ADR-003：AI 直接写记忆

**背景**：候选/审批队列会增加用户操作成本；agent 在对话中知道哪些结论应当长期保存。
**决策**：`memory_write` 直接写入 `active`；以 stable `topic` 做 upsert，要求 decision/lesson 提供 `rationale`，用 `conditions`、scope、audit 做约束。
**影响**：写入链路短；错误内容可由 UI/工具直接修正并保留审计和版本历史；不提供候选/人工批准流程。

## ADR-004：项目/全局作用域与稳定项目 key

**背景**：不同项目的技术决策不应默认成为全局结论；同一项目在多台设备上应归到同一个项目。
**决策**：项目 key 依次来源：`.membridge-project.json` 的 `key`、git `origin`、目录 basename；记忆/文档/技能支持 global 与 project 作用域；默认只检索当前项目 + global，`scope=all` 需显式指定。
**影响**：同名目录可能共享 key（可用 marker 覆盖）；跨项目查询是显式操作。

## ADR-005：Bootstrap Gate 与 context_version

**背景**：仅靠提示词无法保证客户端先加载身份和上下文。
**决策**：MCP instructions 要求先调用 `agent_bootstrap`；服务端签发 `context_version`（hash identity、directives、项目约定）；后续调用必须带有效 context。
**影响**：缺少 bootstrap 返回 `BOOTSTRAP_REQUIRED`；身份/指令/项目约定变化后旧 context 返回 `CONTEXT_STALE`；新增记忆不会使会话失效。

## ADR-006：版本历史、归档与备份

**背景**：AI 直接写入需要可回滚；长期记忆需要衰减机制。
**决策**：写入前把旧内容存入 `memory_revisions`；支持 history、revert、as_of；用 decay 归档而非删除，pinned 与 decision/lesson/preference 不自动归档；SQLite 在线备份默认保留 14 份。
**影响**：可以回看和恢复旧结论；数据库备份不含技能文件夹，技能文件需和数据目录一起备份或使用 JSON export。

## ADR-007：混合检索与可选 embedding

**背景**：中文和英文都需要可用的词法检索；真实语义模型是可选部署条件。
**决策**：默认使用确定性 hash 向量 + SQLite FTS5/BM25；可切换 model2vec 或 OpenAI 兼容 embedding 端点；按 BM25、向量、salience、RRF 和精确匹配融合排序。
**影响**：默认零外部模型依赖、可离线运行；切换 embedding 模型需要重新索引；搜索结果提供 `strength`/`min_score` 让调用方知道命中强度。

## ADR-008：文档与文件夹技能

**背景**：短结论适合放记忆，长内容和可执行流程需要单独承载。
**决策**：文档保存 Markdown，按 path upsert；技能是 `SKILL.md` + scripts/references/assets 的文件夹包，文件落盘在数据目录。
**影响**：文档全文通过 `doc_read` 按需取；技能可以通过 MCP 读写单个文件，也可以用 Web 控制台或上传文件夹维护。

## ADR-009：账号会话 + API token + 反向代理 TLS

**背景**：Web 控制台需要人类登录，MCP 客户端需要机器凭证；个人服务不想引入 OIDC。
**决策**：单 admin 账号（可修改用户名/密码）提供 Web 会话；每设备 API token 提供 MCP 凭据；兼容静态 `MEMBRIDGE_TOKEN`；TLS 由 Caddy/Cloudflare/Tailscale 等反向代理终止。
**影响**：公网部署需设置 `MEMBRIDGE_COOKIE_SECURE`、`MEMBRIDGE_TRUST_PROXY` 并修改默认密码；账号鉴权不等于多租户 ACL。

## ADR-010：单文件 Web 控制台

**背景**：不想为一个小型自部署服务增加 Node 构建链或外部 CDN。
**决策**：`webui.html` 单文件提供 Material 3 风格控制台；CodeMirror 静态资源在本地，第一次打开编辑器时加载；列表和搜索按 20 条分页，滚动触底或“加载更多”追加。
**影响**：首屏轻，运行依赖少；功能扩展时需保持 HTML/CSS/JS 单文件结构。

## ADR-011：中心 Hub 单点、单端口 HTTP/JSON-RPC

**背景**：多设备共享同一数据源，但部署复杂度应保持很低。
**决策**：Hub 通过一个 HTTP 端口提供 WebUI、`/rpc`、登录、token、health、export；客户端和 Web 都调用同一套 `AgentSyncService` 方法。
**影响**：部署和备份简单；服务是单点；多个设备共享一个 Hub 的内容。

## ADR-012：当前版本范围

**背景**：产品聚焦个人开发者的自部署记忆中枢。
**决策**：当前版本提供单用户、中心 SQLite、单 Hub、可编辑 Web 控制台和 MCP 客户端接入。
**范围边界**：多租户团队权限/SSO、端到端加密、服务端 LLM 抽取与候选审批、离线 op log/CRDT、外部 PostgreSQL/Redis/对象存储、图数据库均不在当前版本范围。
