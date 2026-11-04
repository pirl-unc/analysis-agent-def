"""Tests for tools/render_process_reference.py. Run: python3 -m pytest tests"""
import csv
import os
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO

ROOT = pathlib.Path(__file__).resolve().parents[1]
# Scratch lives outside the tests' folder, which is read-only where the shared code is
# installed (/agent_lib/tests); RRD_TEST_SCRATCH names another place.
SCRATCH = (pathlib.Path(os.environ.get("RRD_TEST_SCRATCH") or tempfile.gettempdir()) / "raft_run_designer_tests")
SCRATCH.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "tools"))
import render_process_reference as rpr  # noqa: E402

PIPELINE = pathlib.Path(os.environ.get("RRD_PIPELINE", "/project/raft_run_designer/output/pipeline"))   # the reference's home in the project (RRD-B11)


def row(name, **kw):
    r = {c: f"{c} of {name}" for c in rpr.COLUMNS}
    r.update(process=name, **kw)
    return r


class RenderProcessReference(unittest.TestCase):
    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH))
        self.tsv = self.dir / "t.tsv"
        self.page = self.dir / "p.md"
        self.page.write_text(f"# Page\n\nProse above.\n\n{rpr.BEGIN}\nold\n{rpr.END}\n\nProse below.\n")

    def write(self, rows, columns=rpr.COLUMNS):
        with open(self.tsv, "w", newline="") as f:
            w = csv.DictWriter(f, columns, delimiter="\t", lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    def run_main(self, *extra):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = rpr.main([str(self.tsv), str(self.page), *extra])
        return code, out.getvalue() + err.getvalue()

    def test_entries_written_between_markers_and_prose_kept(self):
        self.write([row("star_map"), row("fastp")])
        self.assertEqual(self.run_main()[0], 0)
        text = self.page.read_text()
        self.assertTrue(text.startswith("# Page\n\nProse above.\n"))
        self.assertTrue(text.endswith("\n\nProse below.\n"))
        self.assertNotIn("\nold\n", text)
        self.assertLess(text.index("#### `fastp`"), text.index("#### `star_map`"))
        self.assertIn("* **Called from:** called_from of fastp.", text)
        self.assertIn("* **Release changes:** release_changes of fastp.", text)

    def test_no_column_says_what_a_step_is_for(self):
        # The purpose of a step in an analysis is the analysis agent's (RAF-B12, the user, 2026-10-21).
        for col in ("what_it_does", "arm", "stage", "basis", "basis_source"):
            self.assertNotIn(col, rpr.COLUMNS)
        self.write([row("fastp")])
        self.run_main()
        entry = self.page.read_text().split("#### `fastp`", 1)[1].split(rpr.END)[0]
        self.assertEqual([line.split(":**")[0] for line in entry.strip().splitlines()],
                         ["* **Defined", "* **Called from", "* **Tool", "* **Takes", "* **Runs",
                          "* **Tasks", "* **Release changes"])

    def test_check_passes_when_in_step_and_fails_when_a_row_changes(self):
        self.write([row("blastp")])
        self.run_main()
        self.assertEqual(self.run_main("--check")[0], 0)
        self.write([row("blastp", tool="a new tool")])
        code, msg = self.run_main("--check")
        self.assertEqual(code, 1)
        self.assertIn("differ", msg)

    def test_repeated_process_name_refused(self):
        self.write([row("blastp"), row("blastp")])
        code, msg = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("appears twice", msg)

    def test_empty_cell_refused(self):
        self.write([row("blastp", tool=" ")])
        code, msg = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("column tool is empty", msg)

    def test_em_dash_refused(self):
        self.write([row("blastp", condition="fails \u2014 ignored")])
        code, msg = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("em dash", msg)

    def test_wrong_columns_refused(self):
        self.write([row("blastp")], columns=rpr.COLUMNS[:-1])
        self.assertEqual(self.run_main()[0], 2)

    def test_page_without_markers_refused_and_left_alone(self):
        self.write([row("blastp")])
        self.page.write_text("# no markers\n")
        self.assertEqual(self.run_main()[0], 2)
        self.assertEqual(self.page.read_text(), "# no markers\n")

    @unittest.skipUnless(PIPELINE.is_dir(), "the project's pipeline folder is not bound here")
    def test_lens_01_page_matches_its_table(self):
        tsv = PIPELINE / "lens_01_processes.tsv"
        page = PIPELINE / "lens_01_processes.md"
        rows = rpr.read_rows(tsv)
        self.assertEqual(len(rows), 66)
        self.assertEqual(rpr.splice(page.read_text(), rpr.render(rows)), page.read_text())


if __name__ == "__main__":
    unittest.main()
