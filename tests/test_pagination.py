from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from membridge.service import AgentSyncService


class PaginationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.svc = AgentSyncService(Path(self.tmp.name) / "pagination.db")
        self.ctx = self.svc.bootstrap(project_path="pagination-demo")["context_version"]

    def tearDown(self) -> None:
        self.svc.close()
        self.tmp.cleanup()

    def test_memory_list_pages_without_overlap(self) -> None:
        for i in range(25):
            self.svc.memory_add(self.ctx, f"pagination memory item {i}", type="fact")
        pages = [
            self.svc.memory_list(self.ctx, scope="all", limit=10, offset=offset)
            for offset in (0, 10, 20)
        ]
        self.assertEqual([page["total"] for page in pages], [25, 25, 25])
        self.assertEqual([page["count"] for page in pages], [10, 10, 5])
        self.assertEqual([page["has_more"] for page in pages], [True, True, False])
        ids = [item["id"] for page in pages for item in page["items"]]
        self.assertEqual(len(ids), 25)
        self.assertEqual(len(set(ids)), 25)

    def test_doc_list_pages(self) -> None:
        for i in range(7):
            self.svc.doc_add(self.ctx, path=f"docs/page-{i}.md", content=f"doc {i}")
        first = self.svc.doc_list(self.ctx, scope="all", limit=3)
        last = self.svc.doc_list(self.ctx, scope="all", limit=3, offset=6)
        self.assertEqual(first["total"], 7)
        self.assertEqual(first["count"], 3)
        self.assertTrue(first["has_more"])
        self.assertEqual(last["count"], 1)
        self.assertFalse(last["has_more"])

    def test_skill_list_pages(self) -> None:
        for i in range(3):
            self.svc.skill_add(self.ctx, name=f"pagination-skill-{i}", trigger="paging", steps=["one"])
        first = self.svc.skill_list(self.ctx, limit=2)
        last = self.svc.skill_list(self.ctx, limit=2, offset=2)
        self.assertEqual(first["total"], 3)
        self.assertEqual(first["count"], 2)
        self.assertTrue(first["has_more"])
        self.assertEqual(last["count"], 1)
        self.assertFalse(last["has_more"])

    def test_search_pages(self) -> None:
        for i in range(6):
            self.svc.memory_add(self.ctx, f"pagination search token {i}", type="fact")
        ids: list[str] = []
        total = None
        for offset in (0, 2, 4):
            page = self.svc.memory_search(self.ctx, "pagination search", k=2, offset=offset, touch=False)
            total = page["total"]
            ids.extend(item["id"] for item in page["items"])
        self.assertEqual(total, 6)
        self.assertEqual(len(ids), 6)
        self.assertEqual(len(set(ids)), 6)

    def test_audit_list_prefix_filter_and_pages(self) -> None:
        for i in range(5):
            self.svc.memory_add(self.ctx, f"audit memory {i}", type="fact")
        self.svc.doc_add(self.ctx, path="docs/audit.md", content="audit doc")
        first = self.svc.audit_list(limit=2, offset=0, prefixes=["memory."])
        second = self.svc.audit_list(limit=2, offset=2, prefixes=["memory."])
        self.assertGreaterEqual(first["total"], 5)
        self.assertEqual(first["count"], 2)
        self.assertEqual(second["count"], 2)
        items = first["items"] + second["items"]
        self.assertTrue(all(item["action"].startswith("memory.") for item in items))
        self.assertEqual(len({item["id"] for item in items}), 4)


if __name__ == "__main__":
    unittest.main()
