"""Tests for tools/make_takara_umi_pair.py. Run: python3 -m unittest discover -s tests

The library is `data/repseqio_v5_1_mouse_trb_subset.json`: the 11 genes the builder names,
with their sequence fragments, taken unchanged from the mouse entry of
`libraries/repseqio.v5.1.json` (SHA-256 38ce47e0611e57437c450306f62f79a6ce64087baea7667fbfecf3db66dd2036)
inside the `mixcr.jar` of `benjaminvincentlab/mixcr@sha256:f4d4e5f575dc5d66cf0bded6a42534da9e4836841e9d07c19bb829224958daa2`.
The builder gives byte-identical output from this subset and from the whole library.
"""
import collections
import gzip
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import make_takara_umi_pair as mk  # noqa: E402

LIBRARY = pathlib.Path(__file__).resolve().parent / "data" / "repseqio_v5_1_mouse_trb_subset.json"


def fastq(path):
    with gzip.open(path, "rt") as fo:
        lines = fo.read().splitlines()
    return [(lines[i], lines[i + 1], lines[i + 3]) for i in range(0, len(lines), 4)]


class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = pathlib.Path(cls.tmp.name) / "pair"
        mk.build(str(LIBRARY), str(cls.out))
        cls.r1 = fastq(cls.out / "takara_umi_R1.fastq.gz")
        cls.r2 = fastq(cls.out / "takara_umi_R2.fastq.gz")
        rows = (cls.out / "expected_counts.tsv").read_text().splitlines()
        header = rows[0].split("\t")
        cls.expected = {r.split("\t")[0]: dict(zip(header, r.split("\t"))) for r in rows[1:]}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_reads_pair_up_by_name(self):
        self.assertEqual(len(self.r1), 37)
        self.assertEqual([h.split()[0] for h, _, _ in self.r1], [h.split()[0] for h, _, _ in self.r2])

    def test_read_2_is_umi_linker_then_transcript_5_prime_end(self):
        for _, seq, qual in self.r2:
            self.assertEqual(len(seq), mk.READ_LENGTH)
            self.assertEqual(len(qual), mk.READ_LENGTH)
            self.assertEqual(seq[12:19], "GTACGGG")
            self.assertTrue(set(seq[:12]) <= set("ACGT"))

    def test_read_1_is_seven_variable_bases_tt_then_trbc_primer(self):
        for _, seq, _ in self.r1:
            self.assertEqual(seq[7:9], "TT")
            self.assertEqual(seq[9:34], "GGGTGGAGTCACATTTCTCAGATCC")

    def test_read_1_reaches_the_cdr3_of_its_clonotype(self):
        for header, seq, _ in self.r1:
            label = header.split(":")[2][0]
            self.assertIn(mk.revcomp(self.expected[label]["cdr3_nt"]), seq)

    def test_umis_per_clonotype_match_the_table(self):
        umis = collections.defaultdict(set)
        reads = collections.Counter()
        for header, seq, _ in self.r2:
            label = header.split(":")[2][0]
            umis[label].add(seq[:12])
            reads[label] += 1
        for label, row in self.expected.items():
            self.assertEqual(reads[label], int(row["reads"]), label)
            self.assertEqual(len(umis[label]), int(row["umis"]), label)

    def test_each_error_umi_is_one_substitution_from_its_molecule(self):
        by_name = {h.split()[0].split(":")[2]: s[:12] for h, s, _ in self.r2}
        for label in ("A", "B"):
            error, parent = by_name[f"{label}_m1_umi_error"], by_name[f"{label}_m1"]
            self.assertEqual(sum(a != b for a, b in zip(error, parent)), 1, label)
        others = {u for n, u in by_name.items() if not n.endswith("_umi_error")}
        for u in others:
            for o in others - {u}:
                self.assertGreaterEqual(sum(a != b for a, b in zip(u, o)), 5)

    def test_only_the_error_base_of_an_error_read_is_below_q40(self):
        for header, seq, qual in self.r2:
            name = header.split()[0].split(":")[2]
            low = {i: ord(c) - 33 for i, c in enumerate(qual) if c != "I"}
            if name == "A_m1_umi_error":
                self.assertEqual(low, {6: 15})
            else:
                self.assertEqual(low, {}, name)
        for _, _, qual in self.r1:
            self.assertEqual(set(qual), {"I"})

    def test_molecule_reads_follow_the_design(self):
        names = collections.Counter(h.split()[0].split(":")[2] for h, _, _ in self.r2)
        self.assertEqual(names["A_m1"], 5)
        self.assertEqual(names["A_m1_umi_error"], 1)
        self.assertEqual(names["B_m1"], 6)
        self.assertEqual(names["B_m1_umi_error"], 1)
        self.assertEqual(names["B_m2"], 2)
        self.assertEqual(names["C_m1"], 7)

    def test_productive_flags(self):
        self.assertEqual({k: v["productive"] for k, v in self.expected.items()},
                         {"A": "yes", "B": "yes", "C": "yes", "D": "no"})
        self.assertEqual({k: v["mixcr_molecules"] for k, v in self.expected.items()},
                         {"A": "3", "B": "3", "C": "1", "D": "2"})
        self.assertEqual(self.expected["B"]["molecules"], "2")

    def test_output_is_byte_identical_on_a_second_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            again = pathlib.Path(tmp) / "pair"
            mk.build(str(LIBRARY), str(again))
            for name in ("takara_umi_R1.fastq.gz", "takara_umi_R2.fastq.gz", "expected_counts.tsv"):
                self.assertEqual((again / name).read_bytes(), (self.out / name).read_bytes(), name)


class MixcrModel(unittest.TestCase):
    """The fold rule as read from MiXCR 4.7.0's corrector, with the preset's settings."""

    def test_critical_expected_count(self):
        self.assertAlmostEqual(mk.critical_lambda(), 0.04540, places=4)

    def test_the_host_run_of_2026_10_26_is_reproduced(self):
        # A 5-read molecule and a 1-read variant at Q40: lambda 0.0055, not folded.
        self.assertFalse(mk.mixcr_folds(5, 1, 40))

    def test_quality_decides_for_a_small_molecule(self):
        self.assertFalse(mk.mixcr_folds(5, 1, 25))
        self.assertTrue(mk.mixcr_folds(5, 1, 20))
        self.assertTrue(mk.mixcr_folds(5, 1, 15))

    def test_depth_decides_at_q40(self):
        self.assertFalse(mk.mixcr_folds(41, 1, 40))
        self.assertTrue(mk.mixcr_folds(42, 1, 40))
        self.assertFalse(mk.mixcr_folds(173, 2, 40))
        self.assertTrue(mk.mixcr_folds(174, 2, 40))

    def test_a_base_below_min_quality_is_not_a_core_fold(self):
        self.assertFalse(mk.mixcr_folds(5, 1, 11))


class Refusals(unittest.TestCase):
    def test_refuses_an_existing_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(mk.main(["--library", str(LIBRARY), "--out", tmp]), 2)

    def test_refuses_a_library_without_a_named_gene(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib = pathlib.Path(tmp) / "lib.json"
            lib.write_text('[{"taxonId": 10090, "genes": [], "sequenceFragments": []}]')
            self.assertEqual(mk.main(["--library", str(lib), "--out", str(pathlib.Path(tmp) / "o")]), 2)


if __name__ == "__main__":
    unittest.main()
