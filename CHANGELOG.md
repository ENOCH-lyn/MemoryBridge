# Changelog

All notable changes to MemoryBridge are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/).

## 0.4.1 - 2026-12-16

### Added

- Web console pagination: memories, search results, documents, skills and activity
  load 20 items at a time and append the next page on scroll or via "加载更多".
- List/search/activity RPCs now support `limit` / `offset` and return `total` /
  `has_more`; activity supports action prefix filtering.
- CodeMirror assets load on demand when a document or skill editor is first opened.
- Repository hygiene: Apache-2.0 license, CI workflow (tests, lint, build and Docker
  image), contribution and security guides, changelog, issue/PR templates.
- Static assets are served with a cache header instead of `no-store`.

### Documentation

- Rewrote the product requirements, architecture, ADR and implementation docs
  against the 0.4.1 implementation; removed obsolete planning snapshots and
  marked earlier research as historical background.

### Fixed

- Web admin sessions can now read/update/delete memory and skill records that
  appear in the all-projects console list; API tokens keep agent scope.
- Project keys stay stable for Windows-style paths on non-Windows hubs
  (trailing backslash no longer creates a second project).
- `pyproject.toml` version now matches `membridge.__version__`.
- `Server` header now reports the actual package version.
- Stale docs about account authentication, TLS, bootstrap limits and test count.
- Unused imports/variables flagged by Ruff.

## 0.4.0 - 2026-11-13

### Added

- Slimmer bootstrap and search payloads (~1.5k tokens by default), optional
  `memory_get`, search `strength` and `min_score` filtering.
- Project path handling fixes and IPv4-pinned outbound HTTP with retries.

### Fixed

- Web sessions can read/delete documents across project scope as administrators.
- Bootstrap no longer writes an audit row by default.
