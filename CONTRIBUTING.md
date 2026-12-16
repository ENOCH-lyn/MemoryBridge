# Contributing to MemoryBridge

Thanks for helping improve MemoryBridge. This is a small, self-hosted project;
clear, tested, and documented changes are more valuable than large unreviewed
refactors.

## Development setup

Requirements: Python 3.11+ (standard library + SQLite; no runtime third-party
dependencies).

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
python -X utf8 -m unittest discover -s tests -v
ruff check .
python -m build
```

`dev` installs Ruff and the `build` package. You can run the test suite without
any third-party packages because the project uses only the standard library.

## Ways to contribute

- Fix a bug or improve error handling.
- Improve documentation, examples, translations, or deployment guides.
- Add a focused regression test for a real issue.
- Improve retrieval/UI/security without changing the single-user, stdio-friendly
  design.

## Ground rules

- Read [AGENTS.md](AGENTS.md) before changing product behavior or documentation.
- Keep the core runtime dependency-free unless there is a strong reason.
- Preserve the single-file SQLite and single-port deployment model.
- Do not commit secrets, `.env`, databases, backups, tokens, or personal
  memories.
- Add or update tests for every behavior change. Run the full suite before
  opening a pull request.
- Update `README.md`, `doc/README.md`, and the relevant design/acceptance note
  when a user-visible contract changes.
- Keep the Web console self-contained: no Node build step and no external CDN.

## Commit style

Use `<type>(<scope>): <Chinese summary>` (or an English summary where more
natural), for example:

```text
feat(ui): 列表分页与懒加载
fix(project): 稳定 Windows 路径的项目 key
docs(security): 补充部署安全检查
```

Use `feat`, `fix`, `docs`, `chore`, `refactor`, `test`, or `analysis`. Do not
force-push shared history.

## Licensing

By contributing, you agree that your contributions are licensed under the
project's [Apache-2.0 license](LICENSE).
