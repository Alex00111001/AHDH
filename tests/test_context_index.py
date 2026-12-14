from pathlib import Path
import tempfile
import unittest

from ahdh.context import select_context
from ahdh.repository import git


class ContextIndexTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        home = Path(scratch.name)
        self.repo = home / "repo"
        self.repo.mkdir()
        self.db = home / "analysis.sqlite"
        git(self.repo, "init", "-q", "--template=")
        (self.repo / "shop").mkdir()
        (self.repo / "shop/__init__.py").write_bytes(b"")
        (self.repo / "shop/shipping.py").write_bytes(
            b"from .fee import LIMIT\ndef shipping(cents):\n    return cents >= LIMIT\n")
        (self.repo / "shop/fee.py").write_bytes(b"LIMIT = 5000\n")
        (self.repo / "shop/unused.py").write_bytes(b"OTHER = 33\n")
        self.base = self.commit()

    def commit(self):
        git(self.repo, "add", ".")
        git(self.repo, "-c", "user.name=Evaluation", "-c", "user.email=ahdh@example.invalid",
            "commit", "-qm", "Index fixture")
        return git(self.repo, "rev-parse", "HEAD").stdout.decode().strip()

    def select(self, revision, symbol="shipping"):
        return select_context(self.repo, revision, (), (symbol,), "Change", self.db)

    def test_reads_only_new_blobs_and_preserves_relative_imports(self):
        cold = self.select(self.base)
        self.assertEqual(list(cold.files), ["shop/shipping.py", "shop/fee.py"])
        self.assertEqual(cold.index_stats["blobs_read"], 4)
        warm = self.select(self.base)
        self.assertEqual(warm.metadata, cold.metadata)
        self.assertEqual(warm.index_stats["blobs_read"], 0)

        (self.repo / "shop/fee.py").write_bytes(b"LIMIT = 4317\n")
        current = self.select(self.commit())
        self.assertEqual(current.index_stats["blobs_read"], 1)
        self.assertEqual(current.files["shop/fee.py"], "LIMIT = 4317\n")
        self.assertEqual(self.select(self.base).files["shop/fee.py"], "LIMIT = 5000\n")

    def test_rename_reuses_blob_and_resolves_new_module_path(self):
        self.select(self.base)
        git(self.repo, "mv", "shop/shipping.py", "shop/shipping_new.py")
        moved = self.select(self.commit(), "shop.shipping_new.shipping")
        self.assertEqual(list(moved.files), ["shop/shipping_new.py", "shop/fee.py"])
        self.assertEqual(moved.index_stats["blobs_read"], 0)

    def test_large_import_is_retrieved_as_read_only_fragment(self):
        target = self.repo / "shop/fee.py"
        target.write_bytes(b"LIMIT = 5000\n" + b"# large dependency\n" * 800)
        context = self.select(self.commit())
        self.assertIn("LIMIT = 5000", context.files["shop/fee.py"])
        self.assertNotIn("large dependency", context.files["shop/fee.py"])
        self.assertEqual(context.metadata["shop/fee.py"]["line_ranges"], [[1, 1]])
        self.assertEqual(context.editable, ("shop/shipping.py",))
        self.assertNotIn("shop/fee.py", context.omitted)

    def test_corrupt_cache_falls_back_to_git(self):
        self.db.write_bytes(b"Not a SQLite database")
        selection = self.select(self.base)
        self.assertEqual(selection.index_stats["cache_available"], 0)
        self.assertIn("shop/fee.py", selection.files)


if __name__ == "__main__":
    unittest.main()
