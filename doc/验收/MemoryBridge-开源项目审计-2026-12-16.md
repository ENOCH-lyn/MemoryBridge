# MemoryBridge 开源项目审计

日期：2026-12-16
范围：仓库结构、文档、许可、社区文件、测试与 CI、打包、安全、UI 性能。不是渗透测试，也不是对全部产品需求的功能验收。
基线：`7388d1a`（列表分页与懒加载已提交，其余开源仓库化工作尚未做）。

## 1. 评分

按常见开源仓库检查项自评，100 分制：

| 维度 | 权重 | 修复前 | 修复后 |
| --- | ---: | ---: | ---: |
| 文档与可发现性 | 15 | 12 | 14 |
| 许可与社区 | 15 | 4 | 13 |
| 测试与 CI | 20 | 12 | 18 |
| 打包与发布 | 10 | 4 | 9 |
| 安全策略与部署 | 15 | 11 | 13 |
| 代码质量与维护性 | 15 | 11 | 13 |
| 性能与 UX | 10 | 8 | 9 |
| **总分** | **100** | **62** | **89** |

评分用于比较修复前后的工程完整度，不代表第三方认证。

## 2. 问题与修复

### P0

1. **缺少 LICENSE。** README 仍写着“许可待定”，仓库里没有许可证文件。
   修复：按 README 原建议采用 Apache-2.0，新增 `LICENSE` 与 `NOTICE`；`pyproject.toml` 增加 SPDX 许可与 license-files。
   如需配合课程要求改用其他许可，替换文件即可。
2. **一个真实测试长期失败。** `test_project_path_keeps_caller_spelling_when_hub_cannot_see_it` 在非
   Windows 主机上给 Windows 路径生成两个 project key（末尾反斜杠改变了 basename）。
   修复：`_project_key()` 对 Windows 风格路径使用 `PureWindowsPath`，同一路径的不同写法归为同一项目。
3. **没有 CI。** 修复：新增 `.github/workflows/ci.yml`，在 Python 3.11–3.13 上跑测试、Ruff、
   构建发行包和 Docker 镜像；新增 Dependabot 配置。

### P1

4. **版本不一致。** `pyproject.toml` 是 0.3.0，`membridge.__version__` 是 0.4.0，HTTP `Server` 头写死 0.2。
   修复：统一为 0.4.1，`Server` 头改用 `__version__`。
5. **打包元数据不完整。** 修复：补齐 license、keywords、classifiers、项目 URL、dev 可选依赖，
   把静态资源目录加入 packages 配置，消除 setuptools 的 “Package would be ignored” 警告。
6. **缺少社区文件。** 修复：新增 `CONTRIBUTING.md`、`SECURITY.md`、`CODE_OF_CONDUCT.md`、
   `CHANGELOG.md`、Issue 模板、PR 模板。
7. **文档与实际不一致。**
   - README 的“Hub 只有 Bearer token、没有账号/TLS”已过期；
   - README 的测试数仍是 67；
   - `doc/README.md` 仍写向量检索未完成、日期停在 2026-10-22；
   - `.env.example` 写 bootstrap 上限 100，代码是默认 12 / 上限 50。
   修复：以上文字全部按当前实现更新，并补充本审计文档。
8. **静态资源用了 `Cache-Control: no-store`。** CodeMirror 改为按需加载后，每次重新打开编辑器仍会重新下载。
   修复：静态文件返回 `public, max-age=86400`，HTML 与 API 仍为 `no-store`。
9. **基础 lint 不干净。** 修复：删除未使用导入/变量，新增 Ruff 配置（`E9` + `F`）并接入 CI。

### P2 / 仍待补

- UI 目前只有一次性无头 Chrome 实测，没有把浏览器回归测试纳入 CI。
- 没有覆盖率报告/覆盖率门禁。
- op log、字段级冲突合并、服务端 LLM 抽取仍属于产品后续阶段，不在本轮改动范围。
- 真实多客户端 + 真实 LLM 的端到端验收依赖外部模型，CI 不做。

## 3. 验证记录

- `python -X utf8 -m unittest discover -s tests -v`：73 个测试通过（本地 Python 3.12/3.13 复核）。
- `ruff check .`：通过。
- `python -m build`：生成 `membridge-0.4.1` 的 wheel 与 sdist，wheel 内含 `webui.html`、
  CodeMirror 静态资源和 LICENSE。
- 服务器 Docker 构建通过；启动容器后 `/health` 返回 `{"ok": true, "service": "membridge", "version": "0.4.1"}`。
- 无头 Chrome（本地合成数据）：记忆 20→40→50/50、文档 20→27/27、技能 20→24/24、
  活动 20→40/102、搜索 20→40/45；CodeMirror 打开编辑器前为 `undefined`，打开后加载；
  无控制台错误。
- 未做：渗透测试、真实公网部署后的浏览器回归、功能验收的完整重跑。
