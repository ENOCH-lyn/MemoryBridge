# MemoryBridge 验收与开源审计记录

- 版本：0.4.1
- 日期：2026-12-16
- 关联：本文记录自动化测试、构建、浏览器、Docker、线上部署与开源仓库审计结果。需求与范围见 [产品需求文档](../需求/MemoryBridge-产品需求文档.md)。

## 1. 自动化与构建验证

- `python -X utf8 -m unittest discover -s tests -v`：75 个测试通过（Python 3.12 / 3.13）。
- `ruff check .`：通过（规则集 E9 + F）。
- `python -m build`：生成 `membridge-0.4.1` 的 wheel 与 sdist；wheel 包含 `webui.html`、CodeMirror 静态资源以及 LICENSE/NOTICE。
- Docker：在服务器上构建镜像并启动容器，`/health` 返回：
  `{"ok": true, "service": "membridge", "version": "0.4.1"}`。

## 2. 浏览器验证（无头 Chrome）

使用本地合成数据启动 Hub 后验证：

| 项目 | 结果 |
| --- | --- |
| 登录前 | CodeMirror 未加载（`undefined`） |
| 记忆 | 20 → 40 → 50/50 |
| 文档 | 20 → 27/27 |
| 技能 | 20 → 24/24 |
| 活动 | 20 → 40/102 |
| 记忆搜索 | 20 → 40/45 |
| 概览最近写入 | 仅 3 条 |
| 文档编辑器 | 打开前 CodeMirror 为 `undefined`，打开后加载 |
| 控制台错误 | 0 |

## 3. 线上部署验证

- 服务器进程重启后 `/health` 返回 0.4.1，`Server` 头为 `MemoryBridgeHub/0.4.1`。
- 静态资源返回 `Cache-Control: public, max-age=86400`；HTML/API 为 `no-store`。
- 公网页面包含新的按需加载逻辑；账号 `enoch` 登录成功。
- 部署前代码备份：`/var/lib/membridge/backups/app-20261216-145315.tar.gz`。

## 4. 开源仓库审计

| 维度 | 权重 | 审计前 | 修复后 |
| --- | ---: | ---: | ---: |
| 文档与可发现性 | 15 | 12 | 15 |
| 许可与社区 | 15 | 4 | 13 |
| 测试与 CI | 20 | 12 | 18 |
| 打包与发布 | 10 | 4 | 9 |
| 安全策略与部署 | 15 | 11 | 13 |
| 代码质量与维护性 | 15 | 11 | 13 |
| 性能与 UX | 10 | 8 | 9 |
| **总分** | **100** | **62** | **90** |

已完成的问题修复：

- 补齐 Apache-2.0 LICENSE/NOTICE、CONTRIBUTING、SECURITY、CODE_OF_CONDUCT、CHANGELOG、Issue/PR 模板。
- 新增 GitHub Actions（Python 3.11–3.13 测试、Ruff、构建、Docker）与 Dependabot。
- 统一版本为 0.4.1；补齐 pyproject 元数据、URL、classifiers、dev 依赖与静态资源打包；`Server` 头返回真实版本。
- 修复 Windows 风格路径在非 Windows Hub 上生成两个 project key 的问题；修复 Ruff 检出的未使用导入/变量。
- 静态资源从 `no-store` 改为 24 小时缓存；Web 列表/搜索分页，CodeMirror 按需加载。
- 统一 README、文档索引、AGENTS、env 示例中的版本、测试数量、账号/TLS、bootstrap 上限等描述。

## 5. 文档一致性

- 当前需求、架构、ADR、实现、检索、版本/备份文档均以 0.4.1 实现为准。
- 立项阶段的旧版需求/架构/计划/验收记录已从当前文档树移除，历史版本保留在 Git 历史中。
- 调研文档作为立项背景保留，并在文档索引中说明其技术选型不代表当前实现。
- 当前文档树只描述 0.4.1 已实现的能力；范围边界见 PRD 第 6 节。
