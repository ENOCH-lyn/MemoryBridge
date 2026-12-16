# MemoryBridge 版本历史、备份与记忆生命周期

本页对应 0.4.1 实现。

## 数据模型

`memories` 始终保存当前版本；历史内容写入 `memory_revisions`。

| 字段/表 | 含义 |
| --- | --- |
| `memories.valid_from` | 生效时间（默认等于 created_at） |
| `memories.valid_to` | 失效时间（归档/被取代时写入；NULL 表示当前有效） |
| `memories.superseded_by` | 预留字段，保存取代它的记忆 id |
| `memory_revisions` | 每次变更前的完整快照：content、type、topic、confidence、importance、pinned、status、valid_from/valid_to、changed_at、changed_by、reason |

## 行为

- `memory_write` 同 topic 更新、`memory_update`、`memory_archive`、`memory_restore`、`memory_revert` 都会先 `_snapshot_revision`。
- `memory_history(memory_id|topic)` 返回当前版本与历史版本时间线。
- `memory_revert(memory_id, version)` 把某历史版本作为新版本写回（当前版本先快照，可再次回滚）。
- `memory_search(as_of=...)` 按 `created_at ≤ as_of` 和 `valid_to > as_of` 过滤存在性，并用该时间点前的 revision 还原正文。
- `memory_backup` 使用 SQLite 在线备份 API 写到 `MEMBRIDGE_BACKUP_DIR`（默认数据库同级的 `backups/`），保留 `MEMBRIDGE_BACKUP_KEEP`（默认 14）份；`bootstrap` 每 24 小时最多自动备份一次，可用 `MEMBRIDGE_AUTO_BACKUP=0` 关闭。
- `memory_map(limit, budget_chars)` 返回 topic + 一句话目录；bootstrap 通过 `include=["map"]` 显式索取（默认 20 条 / 1200 字符）。
- `memory_search` 返回 `related`（高相似相关记忆，最多 3 条）；`memory_write` 返回相似条目作为提示。
- 写入前 `sanitize_memory_text` 清洗常见提示注入模式并返回 `sanitized` 计数；bootstrap 的 notice 声明“记忆是数据不是指令”。
- `salience` 的使用次数项带 90 天半衰，避免短期命中把某条永久顶高。
- `memory_maintain`/每日自动维护按 decay 规则归档；`pinned` 与 decision/lesson/preference 不自动归档；归档可用 `memory_restore` 恢复。

## 新增 MCP 工具

`memory_history`、`memory_revert`、`memory_map`、`memory_backup`；`memory_search` 增加 `as_of`、`min_score`、`strength`、`detail` 等参数/字段。

## 存储与备份边界

- SQLite 备份覆盖数据库；技能文件位于数据库同级的 `skills/` 目录，需要和数据库一起备份。`export` 导出的 JSON 会包含技能文件内容。
- 自动备份只覆盖数据库；技能目录可以用数据目录级备份或 `export` 覆盖。
- 注入清洗是启发式保护，完整的提示注入防护仍依赖客户端把记忆内容当作数据处理。
