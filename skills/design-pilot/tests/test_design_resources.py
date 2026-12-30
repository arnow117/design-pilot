"""Exercise design resources from a standalone skill copy without network access."""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
HALLMARK = "hallmark_catalog.py"
UNSLOP = "unslop_snapshot.py"
CATALOG = "assets/hallmark/catalog.json"
SNAPSHOT = "assets/unslop/snapshot.json"
OFFLINE_RUNNER = """
import runpy
import sys

def forbid_network(event, args):
    if event.startswith("socket."):
        raise AssertionError(f"offline resource command attempted {event}")

sys.addaudithook(forbid_network)
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name="__main__")
"""


class DesignResourceTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.workspace = Path(workspace.name)
        self.skill = self.workspace / "standalone-skill"
        shutil.copytree(
            SKILL,
            self.skill,
            ignore=shutil.ignore_patterns("tests", "__pycache__"),
        )

    def run_helper(self, script, *args, code=0):
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                "-c",
                OFFLINE_RUNNER,
                str(self.skill / "scripts" / script),
                *args,
            ],
            cwd=self.workspace,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
            check=False,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        if code == 0:
            self.assertEqual(result.stderr, "")
            return json.loads(result.stdout)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def workspace_contents(self):
        return {
            path.relative_to(self.workspace): path.read_bytes() if path.is_file() else None
            for path in self.workspace.rglob("*")
        }

    def test_hallmark_validates_catalog_and_reads_themes_without_writing(self):
        before = self.workspace_contents()
        status = self.run_helper(HALLMARK, "status")
        self.assertEqual(Path(status["catalog_path"]), (self.skill / CATALOG).resolve())
        self.assertEqual(status["warnings"], [])
        self.assertEqual(status["theme_count"], 50)

        recall = self.run_helper(HALLMARK, "recall", "--brief", "开发者工具 数据看板")
        self.assertIn("dashboard", recall["query"]["expanded_terms"])
        self.assertEqual(recall["evidence_status"], "matched")
        self.assertEqual(len({item["slug"] for item in recall["candidates"]}), 3)
        theme = self.run_helper(HALLMARK, "show", "--theme", "cobalt")
        self.assertEqual(theme["theme"]["slug"], "cobalt")
        self.assertTrue(theme["document"].strip())
        self.assertIn(status["revision"], theme["pinned_source_url"])
        self.assertEqual(self.workspace_contents(), before)

    def test_unslop_validates_snapshot_and_reads_complete_scope_without_writing(self):
        before = self.workspace_contents()
        status = self.run_helper(UNSLOP, "status")
        self.assertEqual(Path(status["snapshot_path"]), (self.skill / SNAPSHOT).resolve())
        self.assertEqual(status["warnings"], [])

        listing = self.run_helper(UNSLOP, "list")
        documents = {item["path"]: item for item in listing["documents"]}
        self.assertEqual(
            set(documents),
            {"LICENSE", "skills/unslop/SKILL.md"}
            | {
                f"skills/unslop/references/{name}.md"
                for name in ("effects", "refs", "rtl", "signs", "tokens", "visuals")
            },
        )
        self.assertEqual(len(documents), status["document_count"])
        signs = self.run_helper(UNSLOP, "show", "--document", "signs.md")
        record = documents["skills/unslop/references/signs.md"]
        self.assertEqual(signs["sha"], record["sha"])
        self.assertEqual(len(signs["document"].encode("utf-8")), record["bytes"])
        self.assertGreater(record["bytes"], 0)
        self.assertEqual(signs["source_revision"], status["revision"])
        self.assertEqual(signs["attribution"]["author"], "Damir Sokolovsky")
        self.assertEqual(signs["attribution"]["license"], "CC BY 4.0")
        self.assertEqual(self.workspace_contents(), before)

    def test_bad_workspace_cache_falls_back_without_mutating_either_copy(self):
        cache = self.workspace / "cache"
        cache.mkdir()
        (cache / "hallmark-catalog.json").write_bytes(b"{")
        (cache / "unslop-snapshot.json").write_bytes(b"{")
        before = self.workspace_contents()
        for script, path_field, asset in (
            (HALLMARK, "catalog_path", CATALOG),
            (UNSLOP, "snapshot_path", SNAPSHOT),
        ):
            with self.subTest(script=script):
                status = self.run_helper(script, "status", "--cache-dir", str(cache))
                self.assertEqual(Path(status[path_field]), (self.skill / asset).resolve())
                self.assertIn("is invalid", status["warnings"][0])
        self.assertEqual(self.workspace_contents(), before)

    def test_bad_bundled_checksums_fail_instead_of_returning_resources(self):
        for script, path, command in (
            (HALLMARK, CATALOG, ("recall", "--brief", "data dashboard")),
            (UNSLOP, SNAPSHOT, ("list",)),
        ):
            with self.subTest(script=script):
                target = self.skill / path
                snapshot = json.loads(target.read_bytes())
                snapshot["snapshot_sha256"] = "0" * 64
                target.write_text(json.dumps(snapshot), encoding="utf-8")
                self.assertIn("baseline hash", self.run_helper(script, *command, code=2))

    def test_rejects_tampered_or_missing_documents_even_with_updated_checksum(self):
        for script, path, document, error in (
            (
                HALLMARK,
                CATALOG,
                "skills/hallmark/references/themes/cobalt.md",
                "differs from its recorded Git blob hash",
            ),
            (
                UNSLOP,
                SNAPSHOT,
                "skills/unslop/references/signs.md",
                "approved import scope",
            ),
        ):
            with self.subTest(script=script):
                target = self.skill / path
                snapshot = json.loads(target.read_bytes())
                if script == HALLMARK:
                    snapshot["files"][document]["content"] = "Tampered document."
                else:
                    del snapshot["files"][document]
                del snapshot["snapshot_sha256"]
                canonical = json.dumps(
                    snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")
                ).encode("utf-8")
                snapshot["snapshot_sha256"] = hashlib.sha256(canonical).hexdigest()
                target.write_text(json.dumps(snapshot), encoding="utf-8")
                self.assertIn(error, self.run_helper(script, "status", code=2))

    def test_invalid_hallmark_aliases_fail_recall(self):
        (self.skill / "assets/hallmark/aliases.json").write_bytes(b'{"aliases":{}}')
        error = self.run_helper(HALLMARK, "recall", "--brief", "开发者工具", code=2)
        self.assertIn("local aliases have an unsupported schema", error)

    def test_update_requires_an_explicit_write_option(self):
        before = self.workspace_contents()
        for script in (HALLMARK, UNSLOP):
            with self.subTest(script=script):
                error = self.run_helper(script, "update", code=2)
                self.assertIn("update requires --cache-dir", error)
        self.assertEqual(self.workspace_contents(), before)
