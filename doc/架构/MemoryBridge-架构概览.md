# MemoryBridge 架构概览

- 版本：0.4.1（2026-12-16）
- 定位：单用户、自部署的个人 agent 身份/记忆/文档/技能同步服务
- 详细需求见 [产品需求文档](../需求/MemoryBridge-产品需求文档.md)，设计决策见 [ADR](MemoryBridge-ADR架构决策文档.md)，实现细节见 [实现说明](../设计/MemoryBridge-实现说明.md)。

## 1. 设计目标

1. **自部署**：Python 3.11+ 标准库 + SQLite，单文件数据库可带走；也提供 Docker Compose 部署。
2. **跨设备**：各设备通过本地 stdio MCP proxy 连接同一个 Hub，读写同一份数据。
3. **跨 agent**：MCP 优先，不绑定某个客户端或运行时。
4. **可治理**：身份版本、项目/全局作用域、topic 更新、审计、版本历史、备份与回滚。
5. **可修正**：AI 可直接维护，Web 控制台也能新建、编辑、删除。
6. **低依赖**：默认不调用外部模型；可用 hash、model2vec 或 OpenAI 兼容 embedding 端点。

## 2. 组件

```mermaid
flowchart LR
  subgraph clients["客户端"]
    MCP["MCP 客户端<br/>Claude Code / Cursor / DSH"]
    CLI["membridge CLI"]
    WEB["浏览器 Web 控制台"]
  end

  subgraph local["本地 / 每台设备"]
    PROXY["membridge serve<br/>stdio MCP server"]
    LOCALDB[("本地 SQLite")]
  end

  subgraph hub["MemoryBridge Hub"]
    HTTP["HTTP Server<br/>remote.py"]
    RPC["/rpc JSON-RPC"]
    UI["webui.html"]
    SVC["AgentSyncService<br/>service.py"]
    DB[("SQLite + FTS5<br/>memories / documents / skills / audit")]
    FILES["skills/ 文件夹"]
    AUTH["auth.py<br/>users / sessions / API tokens"]
    RET["retrieval.py<br/>BM25 + 可选向量"]
  end

  MCP --> PROXY
  PROXY --> LOCALDB
  PROXY -->|HTTP + Bearer| RPC
  CLI --> LOCALDB
  CLI -->|HTTP + Bearer| RPC
  WEB --> UI
  WEB -->|Cookie 会话| RPC
  RPC --> SVC
  UI --> RPC
  SVC --> DB
  SVC --> FILES
  SVC --> AUTH
  SVC --> RET
  HTTP --> UI
```

| 模块 | 职责 |
| --- | --- |
| `cli.py` | `init/seed/status/bootstrap/serve/hub/user/persona/directive/write/remember/search/forget/update/docs/skills/export/import` |
| `mcp_server.py` | MCP stdio JSON-RPC：initialize、tools、resources、prompt |
| `service.py` | Identity、Bootstrap Gate、项目、记忆、文档、技能、审计、备份与生命周期 |
| `db.py` | SQLite schema、WAL、FTS5 索引、迁移辅助 |
| `retrieval.py` | hash/model2vec/HTTP embedding、BM25+向量融合、salience/衰减 |
| `remote.py` | Hub HTTP Server、`/rpc`、会话/API token 认证、静态资源与 `RemoteService` 客户端 |
| `auth.py` | PBKDF2 密码哈希、会话、API token |
| `webui.html` | 单文件 Material 3 控制台；无 Node 构建、无 CDN |
| `netutil.py` | 出站 HTTP 的 IPv4 固定、超时与重试 |

## 3. 关键流程

### 启动与 bootstrap

```text
MCP client → membridge serve（本地 stdio）
  → agent_bootstrap(project_path, agent_id, client)
    → AgentSyncService.bootstrap()
      → ensure_project（marker / git remote / 目录 basename）
      → identity + directives + 项目上下文 + 上下文记忆
      → context_version = hash(identity, directives, project conventions)
      → 写入 sessions(context_version, agent_id, project_id, expires_at)
```

后续所有 memory/doc/skill 调用都带 `context_version`。服务端校验会话和上下文哈希：缺失返回
`BOOTSTRAP_REQUIRED`，过期或身份/项目约定变化返回 `CONTEXT_STALE`。

### 写入与检索

```text
AI 客户端 → memory_write / doc_add / skill_install / identity_update
  → service 校验（Gate、scope、topic、rationale、路径）
  → 直接写入 active 数据（无候选/审批队列）
  → 增量写 FTS5 与 vectors，记录 audit_log
  → 后续 memory_search / doc_search 读取当前有效数据
```

- 记忆按 `project_id + topic` upsert；同一 topic 修正时递增 version，旧内容进 `memory_revisions`。
- `memory_search` 融合 BM25 与可选向量，再按 salience 调制；默认只检索 active。
- 定时/每日的 `memory_maintain` 按衰减归档不再有价值且非 pinned/decision/lesson/preference 的记忆；
  归档可恢复，检索默认排除。

### Web 与 Hub

```text
浏览器 GET / → webui.html
浏览器 POST /rpc → service 方法（session cookie）
MCP/CLI → POST /rpc → service 方法（API token / 静态 token）
```

Hub 的 `GET /health`、`/export`、`/me`、`/tokens`、`/static/*` 等由 `remote.py` 处理；
`/rpc` 只接受 `ALLOWED_METHODS` 中的方法，统一检查认证、JSON 参数和 Gate 错误。

## 4. 数据模型

| 表 | 内容 |
| --- | --- |
| `identity` | 单行身份：name、persona、style、boundaries、version |
| `directives` | global/project 级常驻指令 |
| `projects` | project key、name、path、conventions、软删除时间 |
| `memories` | 当前记忆：type、content、topic、project_id、confidence、importance、pinned、status、来源/证据、版本、hits |
| `memory_revisions` | 每次变更前的完整快照，用于历史与 `as_of` |
| `episodes` | 兼容的原始片段存储；不是主要写入路径 |
| `documents` | Markdown 文档：project_id、path、title、content |
| `skills` | 技能元数据：name、slug、status、description、文件数、dir_path |
| `sessions` | bootstrap 会话：context_version、agent_id、project_id、过期时间 |
| `vectors` | 记忆/文档的向量与模型名 |
| `search_fts` | FTS5 全文索引 |
| `audit_log` | 追加写审计记录 |
| `users` / `auth_sessions` / `api_tokens` | Web 账号、会话与 MCP API token |
| `meta` | 服务内部元数据（如首次 seed、最近备份/维护时间） |

数据默认落在 SQLite 单文件；技能文件在数据库同级的 `skills/` 目录；备份在 `backups/`。
数据库路径可用 `--db` 或 `MEMBRIDGE_DB` 配置。

## 5. 认证与安全

- 密码：PBKDF2-HMAC-SHA256，随机 salt，PBKDF2 迭代 260,000；最小密码长度 8。
- Web 会话：HttpOnly、SameSite=Lax Cookie；HTTPS 下加 Secure；默认 7 天。
- MCP：每用户 API token（只存哈希，明文只展示一次）与可选静态 `MEMBRIDGE_TOKEN`。
- 登录失败按 IP 限流；`MEMBRIDGE_TRUST_PROXY=1` 时使用反向代理提供的真实 IP。
- TLS 由反向代理（Caddy / Cloudflare Tunnel / Tailscale）终止；Hub 默认监听
  `127.0.0.1:8787`，公网部署不要直接暴露 Hub 端口。
- 响应带 CSP、X-Content-Type-Options、X-Frame-Options、Referrer-Policy、Permissions-Policy；
  静态资源带缓存头，HTML/API 不缓存。
- 技能文件与静态资源访问都做路径解析与根目录校验。

## 6. 部署与运行

### 直接运行

```bash
python -m membridge --db /data/membridge.db seed
python -m membridge --db /data/membridge.db hub --host 127.0.0.1 --port 8787
```

### Docker Compose

- `compose.yaml`：Hub 暴露 8787。
- `compose.public.yaml`：Hub 只在内部网络，Caddy 暴露 80/443 并自动证书；设置
  `MEMBRIDGE_COOKIE_SECURE=1`、`MEMBRIDGE_TRUST_PROXY=1`。

### 关键配置

| 变量 | 默认 | 作用 |
| --- | --- | --- |
| `MEMBRIDGE_DB` | `membridge.db` | 数据库路径 |
| `MEMBRIDGE_TOKEN` | 空 | 兼容的静态服务 token |
| `MEMBRIDGE_ADMIN_PASSWORD` | 空 | 首次创建 admin 时的初始密码 |
| `MEMBRIDGE_COOKIE_SECURE` | 空 | 强制 Secure Cookie |
| `MEMBRIDGE_TRUST_PROXY` | 空 | 信任 `X-Real-IP` / `X-Forwarded-For` |
| `MEMBRIDGE_BOOTSTRAP_MEMORY_LIMIT` | 12 | 单 scope bootstrap 记忆上限（最大 50） |
| `MEMBRIDGE_BOOTSTRAP_CHAR_BUDGET` | 3000 | 单 scope bootstrap 字符预算 |
| `MEMBRIDGE_BACKUP_DIR` | 数据库同级 `backups/` | 备份目录 |
| `MEMBRIDGE_BACKUP_KEEP` | 14 | 保留备份份数 |
| `MEMBRIDGE_AUTO_MAINTAIN` | 1 | 每日自动遗忘归档 |
| `MEMBRIDGE_AUTO_BACKUP` | 1 | 每日自动备份 |
| `MEMBRIDGE_EMBED_PROVIDER` | auto | hash / http / model2vec / auto |
| `MEMBRIDGE_EMBED_MODEL` / `MEMBRIDGE_EMBED_URL` / `MEMBRIDGE_EMBED_KEY` | 空 | embedding 配置 |
| `MEMBRIDGE_EMBED_DIM` | 512 | hash/vector 维度 |
| `MEMBRIDGE_SEARCH_WEAK_SCORE` | 0.5 | 搜索 strength=weak 的阈值 |
| `MEMBRIDGE_HTTP_TIMEOUT` | 30 | 出站 HTTP 请求超时（秒） |
| `MEMBRIDGE_IPV4` | 1 | 出站 HTTP 优先 IPv4 |

## 7. 当前范围

当前版本聚焦单用户、自部署、中心 SQLite 形态；不包含多租户团队权限、端到端加密、
服务端 LLM 抽取/审批队列、离线 op log/CRDT、外部 PostgreSQL/Redis/对象存储等形态。
这些属于产品范围边界，不影响上面的已实现能力。
