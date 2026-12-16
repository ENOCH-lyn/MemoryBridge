# MemoryBridge 实现说明

- 版本：0.4.1
- 代码：`membridge/`
- 测试：`tests/`（75 个测试）
- 架构与部署见 [架构概览](../架构/MemoryBridge-架构概览.md)，当前需求见 [产品需求文档](../需求/MemoryBridge-产品需求文档.md)。

## 1. 目标

同一个 MCP 服务让任意客户端在新的会话中恢复同一个 agent 的人格、全局指令、项目上下文、记忆、文档和技能；服务端把身份、项目、作用域、版本、审计和存储做成可检查的约束，不依赖某个客户端的提示词约定。

## 2. 组件与运行模式

| 文件 | 作用 |
| --- | --- |
| `membridge/service.py` | 核心服务：Identity、Bootstrap Gate、项目、memory/doc/skill、审计、备份 |
| `membridge/db.py` | SQLite schema、WAL、FTS5、向量表、迁移 |
| `membridge/auth.py` | 用户名/密码、会话、API token |
| `membridge/remote.py` | Hub HTTP 服务、`/rpc`、认证、静态资源、`RemoteService` |
| `membridge/mcp_server.py` | stdio MCP JSON-RPC：tools/resources/prompts |
| `membridge/webui.html` | 单页 Web 控制台 |
| `membridge/static/codemirror` | 本地 CodeMirror 5（MIT）资源 |
| `membridge/retrieval.py` | Embedding、BM25/向量融合、salience、遗忘计算 |
| `membridge/netutil.py` | 出站 HTTP：IPv4、超时、重试 |
| `membridge/seed.py` | 首次运行演示数据 |

两种模式：

- **本地模式**：`membridge --db DB serve` 直接用本地 SQLite。
- **远程模式**：`membridge serve --remote HUB_URL --token ...` 由 `RemoteService` 通过 HTTP `/rpc` 访问 Hub。

## 3. 数据模型

| 表 | 关键字段/作用 |
| --- | --- |
| `identity` | 单行：name、persona、style_json、boundaries_json、version、updated_at |
| `directives` | scope(global/project)、project_id、content、priority、active |
| `projects` | id、key、name、path、conventions_json、deleted_at（软删除） |
| `memories` | id、project_id、type、content、topic、confidence、importance、pinned、status、rationale、conditions、source、episode_id、evidence_quote、content_hash、version、hits、valid_from/valid_to |
| `memory_revisions` | 旧版本完整快照，支持 history、revert、as_of |
| `episodes` | 兼容的原始片段存储；主写入路径是 `memory_write` |
| `documents` | id、project_id、path、title、content、updated_at |
| `skills` | id、project_id、name、slug、trigger、description、steps_json、manifest_json、dir_path、file_count、status |
| `sessions` | context_version、agent_id、project_id、expires_at |
| `vectors` | owner_kind、owner_id、model、dim、vec |
| `search_fts` | FTS5 全文索引（owner_kind、owner_id、tokens） |
| `audit_log` | at、actor、action、entity、detail_json |
| `users` / `auth_sessions` / `api_tokens` | Web 账号、会话、MCP token |
| `meta` | DB 级元数据（seed、最近维护/备份时间等） |

数据库使用 WAL 与 foreign keys；技能文件落在 `${DB 所在目录}/skills/<skill_id>/`，备份落在
`${DB 所在目录}/backups/`（二者可用环境变量覆盖备份目录）。

## 4. Bootstrap 与上下文

```text
agent_bootstrap(project_path?, agent_id?, client?, include?)
  ├─ ensure_project(project_path)      # marker / git remote / basename → 稳定 key
  ├─ identity、directives、project
  ├─ context_version = sha256(identity.version,
  │                       directives, project.conventions)
  ├─ 写入 sessions(context_version, agent_id, project_id, expires_at)
  └─ 返回 compact global/project memories、available 计数、notice
```

- `context_version` 覆盖身份版本、指令和项目约定；新增记忆不会使会话失效，改人格/指令/项目约定会使旧 context 失效。
- `include` 可选 `projects`（项目索引）、`map`（topic 目录）、`policy`（写入约定）。
- 每条记忆的可注入内容默认只保留 `{id, topic, type, content, age_days}`；`rationale`、`conditions`、证据等用 `memory_get` 取。
- `MEMBRIDGE_BOOTSTRAP_MEMORY_LIMIT` 默认 12（最大 50），`MEMBRIDGE_BOOTSTRAP_CHAR_BUDGET` 默认 3000/scope。

## 5. 写入、治理与生命周期

- `memory_write`：`decision`/`lesson` 需要 `rationale`；按 `project_id + topic` upsert；直接 `active`；记录 `memory_revisions` 与 audit。
- `memory_add`：按内容 hash 等做防重复；支持 candidate 等状态值，但默认写入为 active。
- `memory_update`、`memory_archive`、`memory_restore`、`memory_revert`、`memory_delete`：均做上下文校验、版本快照和审计。
- `memory_feedback` 记录有用性；`memory_stats`、`memory_map` 提供目录/计数；`memory_backup` 做 SQLite 在线备份。
- 记忆文本写入前经过 `sanitize_memory_text` 的提示注入清洗；bootstrap notice 声明记忆是数据而不是指令。
- `memory_maintain`/每日自动维护按 decay 规则归档；`pinned` 与 decision/lesson/preference 不自动归档；归档可恢复。
- 文档按 `project_id + path` 存储，`doc_add` 可新建或更新；`doc_list` 返回 160 字预览，`doc_search` 返回 snippet。
- 技能是文件夹包，`skill_install`/`skill_add` 创建，支持文件读写删除和整包删除。

## 6. 检索

- 词法：SQLite FTS5/BM25；中文用双字/字符特征，英文单词。
- 语义：`hash`（默认、确定性特征哈希）、`model2vec` 本地模型或 OpenAI 兼容 `http` embedding；`MEMBRIDGE_EMBED_PROVIDER=auto` 按可用性选择。
- 融合：BM25 与向量分数加权/RRF 后按 salience 调制；检索默认只看 `active`。
- 返回：`items`、`count`、`total`、`limit`、`offset`、`has_more`、`strength`（none/weak/ok），支持 `min_score`、`detail=compact/full`、`as_of`、`related`。
- 独立文档见 [检索与遗忘](MemoryBridge-检索与遗忘.md)。

## 7. MCP 协议

- 传输：newline-delimited JSON-RPC 2.0 over stdio；stdout 只写协议消息，日志写 stderr。
- 支持协议版本：`2024-11-05`、`2025-03-26`、`2025-06-18`、`2025-11-25`。
- `initialize` 返回 `protocolVersion`、`capabilities`、`serverInfo` 和 instructions；instructions 要求新会话先 `agent_bootstrap`。
- 提供 tools、资源 `memory://identity`、prompt `recall_for_task`；工具包含 bootstrap/identity、memory、memory 历史/备份/维护、doc、skill、project、audit、status 等。
- Gate 错误以 MCP `isError` + `structuredContent.code` 返回；远程模式由本地 proxy 转发并保留错误码。

## 8. Hub HTTP 与 Web 控制台

- `GET /`（WebUI）、`/health`、`/me`、`/tokens`（会话）、`/export`（按权限）、`/static/*`。
- `POST /login`、`/logout`、`/password`、`/account/username`、`/tokens`、`/tokens/{id}`、`/rpc`。
- `/rpc` 的 `method` 必须命中 `ALLOWED_METHODS`；会话请求会按管理员 scope 处理文档读取/删除范围。
- Web 控制台七个视图：概览、记忆、文档、技能、身份、活动、连接；支持 CRUD、项目筛选、API token、修改密码/用户名、导出、健康检查。
- 列表和搜索按 20 条分页：`limit/offset` + `total/has_more`，滚动到底部或点击「加载更多」追加。
- 管理员 Web 会话对跨项目的文档读取/删除以及 memory/skill 操作会自动补 `scope="all"`；MCP API token 仍保持 agent 的当前项目范围。
- CodeMirror CSS/JS 仅在第一次打开文档/技能编辑器时加载；静态资源返回 `Cache-Control: public, max-age=86400`，HTML/API 返回 `no-store`。
- 浏览器通过同源 Cookie 会话；MCP/CLI 使用 API token 或静态 token；认证实现见 `auth.py`/`remote.py`。

## 9. CLI 与数据携带

`membridge --db DB <command>`：

- `init`、`seed`、`status`、`bootstrap`、`hub`、`serve`、`user list|set-password`
- `persona`、`directive`、`write`、`remember`、`search`、`forget`、`update`
- `docs`、`skills`、`export`、`import`

`export` 导出 identity、projects、directives、episodes、memories、documents、skills 与 skill_files 的 JSON；`import` 按该格式导入。

## 10. 测试与验证

- `python -X utf8 -m unittest discover -s tests -v`：75 个测试。
- 测试覆盖 bootstrap/Gate、项目隔离与 key、memory 写/读/更新/历史/备份、retrieval、doc/skill、MCP proxy、HTTP Hub、认证、分页、静态缓存与版本响应头。
- 浏览器验证记录与部署结果见 [验收与审计记录](../验收/MemoryBridge-验收与审计记录-2026-12-16.md)。
