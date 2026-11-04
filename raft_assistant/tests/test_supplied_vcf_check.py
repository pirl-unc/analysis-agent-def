"""Tests for tools/supplied_vcf_check.py. Run: python3 -m pytest tests"""
import gzip
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import supplied_vcf_check as chk  # noqa: E402

# Contig 1 is 30 bases on 3 lines of 10; contig 2 is 12 bases.
SEQ1 = "ACGTACGTAC" "CCCGGGTTTA" "GATTACAGAT"
SEQ2 = "TTTTGGGGCCCC"
OTHER_FAI = "1\t29\t0\t10\t11\n2\t12\t40\t10\t11\n"   # a second assembly: contig 1 is 29 bases
# The canine LENS module in the development clone, which runs a copy of the check.
CLONE_LENS = pathlib.Path("/proj/bgvincentlab/users/dbortone/workflows_dev/repo/modules/workflows/lens")

HEAD = ("##fileformat=VCFv4.2\n"
        "##contig=<ID=1,length=30,assembly=toy>\n"
        "##contig=<ID=2,length=12>\n")
COLS = "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
GOOD = ("1\t2\tV1\tC\tT\t.\t.\tSOMSTAT=candidate_unresolved;ANN=x\n"   # SNV, REF C at 2
        "1\t13\tV2\tCG\tC\t.\tPASS\t.\n"                              # deletion of G after C (C C C G)
        "2\t4\tV3\tT\tTA\t.\t.\t.\n")                                  # insertion after the last T


class SuppliedVcfCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        fa = self.dir / "g.fa"
        lines = [">1"] + [SEQ1[i:i + 10] for i in range(0, 30, 10)] + [">2", SEQ2[:10], SEQ2[10:]]
        fa.write_text("\n".join(lines) + "\n")
        # Offsets: ">1\n" is 3 bytes; contig 1 takes 33; ">2\n" 3 more.
        (self.dir / "g.fa.fai").write_text("1\t30\t3\t10\t11\n2\t12\t39\t10\t11\n")
        self.fa = str(fa)
        self.other = self.dir / "other.fa.fai"
        self.other.write_text(OTHER_FAI)

    def tearDown(self):
        self.tmp.cleanup()

    def vcf(self, text, gz=False):
        path = self.dir / ("s.vcf.gz" if gz else "s.vcf")
        if gz:
            with gzip.open(path, "wt") as fo:
                fo.write(text)
        else:
            path.write_text(text)
        return str(path)

    def run_main(self, args):
        out = StringIO()
        with redirect_stdout(out):
            code = chk.main(args)
        return code, out.getvalue()

    def rules(self, text, known=None):
        fasta = chk.Fasta(self.fa)
        try:
            return chk.check_vcf(self.vcf(text), fasta, known).rules
        finally:
            fasta.close()

    def test_fasta_fetch_crosses_lines(self):
        fasta = chk.Fasta(self.fa)
        self.assertEqual(fasta.fetch("1", 9, 4), "ACCC")
        self.assertEqual(fasta.fetch("2", 10, 3), "CCC")
        fasta.close()

    def test_conforming_file_is_accepted_and_states_somatic_assumption(self):
        code, out = self.run_main([self.vcf(HEAD + COLS + GOOD), self.fa])
        self.assertEqual(code, 0)
        self.assertIn("Somatic status not tested", out)

    def test_bgzip_or_gzip_is_read(self):
        code, _ = self.run_main([self.vcf(HEAD + COLS + GOOD, gz=True), self.fa])
        self.assertEqual(code, 0)

    def test_not_a_vcf_is_refused(self):
        self.assertIn("SV01 file", self.rules("chrom\tpos\n"))

    def test_other_assembly_is_named_by_its_contig_lengths(self):
        head = HEAD.replace("length=30", "length=29")
        code, out = self.run_main([self.vcf(head + COLS + GOOD), self.fa, f"--known-fai", f"Other={self.other}"])
        self.assertEqual(code, 1)
        self.assertIn("this file is on Other, not ROS_Cfam_1.0", out)
        self.assertIn("##contig 1 length 29, ROS_Cfam_1.0 30", out)

    def test_other_assembly_is_named_by_its_reference_alleles(self):
        # The other assembly differs from ours at 1:2 (G, not C) and 1:5 (C, not A); a file
        # written on it, with no ##contig lines, is named from its REFs alone.
        other = self.dir / "other.fa"
        seq = "AGGTCCGTAC" + SEQ1[10:]
        other.write_text(">1\n" + "\n".join(seq[i:i + 10] for i in range(0, 30, 10)) + "\n")
        (self.dir / "other.fa.fai").write_text("1\t30\t3\t10\t11\n")
        text = ("##fileformat=VCFv4.2\n" + COLS + "1\t2\tV1\tG\tT\t.\t.\t.\n"
                "1\t5\tV2\tC\tT\t.\t.\t.\n1\t9\tV3\tA\tT\t.\t.\t.\n")
        code, out = self.run_main([self.vcf(text), self.fa, "--known-fasta", f"Other={other}"])
        self.assertEqual(code, 1)
        self.assertIn("SV04 assembly (by name): 1 failing; 2 of the 2 records whose REF is not "
                      "ROS_Cfam_1.0's match Other: this file is on Other", out)
        # Below half, nothing is named: one REF of three matching another assembly is noise.
        fasta, oth = chk.Fasta(self.fa), chk.Fasta(str(other))
        mixed = text.replace("1\t9\tV3\tA", "1\t9\tV3\tG").replace("1\t5\tV2\tC\tT", "1\t5\tV2\tT\tC")
        rules = chk.check_vcf(self.vcf(mixed), fasta, None, {"Other": oth}).rules
        fasta.close(), oth.close()
        self.assertNotIn("SV04 assembly (by name)", rules)
        self.assertEqual(rules["SV04 assembly (content)"][0], 3)

    def test_missing_contig_line_is_refused(self):
        head = HEAD.replace("##contig=<ID=2,length=12>\n", "")
        self.assertIn("SV03 assembly (declared)", self.rules(head + COLS + GOOD))

    def test_wrong_reference_allele_is_refused(self):
        bad = GOOD.replace("1\t2\tV1\tC\tT", "1\t2\tV1\tG\tT")
        self.assertIn("SV04 assembly (content)", self.rules(HEAD + COLS + bad))

    def test_position_past_contig_end_is_refused(self):
        self.assertIn("SV04 assembly (content)", self.rules(HEAD + COLS + "2\t12\tV9\tCA\tC\t.\t.\t.\n"))

    def test_unknown_contig_is_refused(self):
        self.assertIn("SV04 assembly (content)", self.rules(HEAD + COLS + "chr1\t2\tV9\tC\tT\t.\t.\t.\n"))

    def test_multiallelic_and_symbolic_alleles_are_refused(self):
        r = self.rules(HEAD + COLS + "1\t2\tV8\tC\tT,G\t.\t.\t.\n1\t4\tV9\tT\t<DEL>\t.\t.\t.\n")
        self.assertEqual(r["SV05 alleles"][0], 2)

    def test_untrimmed_or_right_shifted_indel_is_refused(self):
        # The C run is 10-13; a C deleted from it and written at 12 is right of where it belongs.
        r = self.rules(HEAD + COLS + "1\t12\tV1\tCC\tC\t.\t.\t.\n1\t15\tV2\tGG\tGT\t.\t.\t.\n")
        self.assertEqual(r["SV06 normalization"][0], 2)

    def test_complex_substitution_is_normalized(self):
        self.assertEqual(self.rules(HEAD + COLS + "1\t1\tV1\tAC\tGT\t.\t.\t.\n"), {})

    def test_order_and_duplicates(self):
        text = ("1\t5\tV1\tA\tT\t.\t.\t.\n1\t2\tV2\tC\tT\t.\t.\t.\n2\t1\tV3\tT\tA\t.\t.\t.\n"
                "1\t9\tV4\tA\tT\t.\t.\t.\n2\t1\tV5\tT\tA\t.\t.\t.\n")
        # V2 goes backwards, V4 returns to contig 1, V5 returns to contig 2 and repeats V3.
        self.assertEqual(self.rules(HEAD + COLS + text)["SV07 order"][0], 4)

    def test_missing_or_repeated_id_is_refused(self):
        text = "1\t2\t.\tC\tT\t.\t.\t.\n1\t5\tV1\tA\tT\t.\t.\t.\n1\t9\tV1\tA\tG\t.\t.\t.\n"
        self.assertEqual(self.rules(HEAD + COLS + text)["SV08 ID"][0], 2)

    def test_filtered_record_is_refused(self):
        self.assertIn("SV09 FILTER", self.rules(HEAD + COLS + "1\t2\tV1\tC\tT\t.\tLowQual\t.\n"))

    def test_one_sample_must_carry_the_alt(self):
        cols = COLS.rstrip("\n") + "\tFORMAT\tVOR26040001_S5\n"
        text = "1\t2\tV1\tC\tT\t.\t.\t.\tGT:AD\t0/1:5,5\n1\t5\tV2\tA\tT\t.\t.\t.\tGT\t0/0\n"
        r = self.rules(HEAD + cols + text)
        self.assertEqual(list(r), ["SV10 genotype"])
        self.assertEqual(r["SV10 genotype"][0], 1)

    def test_two_samples_are_refused(self):
        cols = COLS.rstrip("\n") + "\tFORMAT\tTUMOR\tNORMAL\n"
        self.assertIn("SV02 samples", self.rules(HEAD + cols + "1\t2\tV1\tC\tT\t.\t.\t.\tGT\t0/1\t0/0\n"))

    def test_supplied_table_is_matched_to_the_manifest(self):
        manifest = self.dir / "samples.tsv"
        manifest.write_text("Patient_Name\tRun_Name\n9-15\tar-9-15\nPN62\tar-PN62\n")
        good = self.vcf(HEAD + COLS + GOOD)
        tsv = self.dir / "supplied.tsv"
        tsv.write_text(f"Patient_Name\tVCF\n9-15\t{good}\nPN62\t{good}\n")
        code, out = self.run_main(["--supplied-tsv", str(tsv), "--manifest", str(manifest), self.fa])
        self.assertEqual(code, 0)
        self.assertEqual(out.count("accepted"), 2)
        tsv.write_text(f"Patient_Name\tVCF\nDH82\t{good}\n9-15\trelative.vcf\n9-15\t{good}\n")
        rep, _ = chk.check_supplied_tsv(str(tsv), str(manifest))
        self.assertEqual(rep.rules["SV11 patients"][0], 3)

    def test_dna_pair_is_refused_with_a_supplied_vcf(self):
        manifest = self.dir / "samples.tsv"
        tsv = self.dir / "supplied.tsv"
        tsv.write_text(f"Patient_Name\tVCF\n9-15\t{self.vcf(HEAD + COLS + GOOD)}\n")
        # Tumour DNA alone has nothing to call from: accepted.
        manifest.write_text("Patient_Name\tRun_Name\n9-15\tar-9-15\n9-15\tad-9-15\n")
        rep, _ = chk.check_supplied_tsv(str(tsv), str(manifest))
        self.assertNotIn("SV12 no DNA pair", rep.rules)
        # A pair for any patient in the manifest is refused, named by its runs.
        manifest.write_text("Patient_Name\tRun_Name\n9-15\tar-9-15\nPN62\tad_PN62\nPN62\tnd-PN62\n")
        rep, _ = chk.check_supplied_tsv(str(tsv), str(manifest))
        self.assertEqual(rep.rules["SV12 no DNA pair"][0], 1)
        line = next(rep.lines())
        self.assertIn("ad_PN62", line)
        self.assertIn("nd-PN62", line)

    def test_usage_error(self):
        for args in ([], ["--table-only", self.fa], ["--supplied-tsv", "t", "--manifest", "m"],
                     ["--table-only", "--supplied-tsv", "t", "--manifest", "m", self.fa]):
            code, _ = self.run_main(args)
            self.assertEqual(code, 2, args)

    def test_fasta_without_fai_is_indexed_in_memory(self):
        fasta = chk.Fasta(self.fa)
        expected = fasta.index
        fasta.close()
        bare = self.dir / "bare.fa"
        bare.write_bytes(pathlib.Path(self.fa).read_bytes())
        fasta = chk.Fasta(str(bare))
        self.assertEqual(fasta.index, expected)
        self.assertEqual(fasta.fetch("1", 9, 4), "ACCC")
        fasta.close()
        code, _ = self.run_main([self.vcf(HEAD + COLS + GOOD), str(bare)])
        self.assertEqual(code, 0)

    def test_table_only_reads_no_genome_and_no_vcf(self):
        manifest = self.dir / "samples.tsv"
        manifest.write_text("Patient_Name\tRun_Name\n9-15\tar-9-15\n")
        tsv = self.dir / "supplied.tsv"
        tsv.write_text("Patient_Name\tVCF\n9-15\t/nonexistent/s.vcf\n")
        code, out = self.run_main(["--table-only", "--supplied-tsv", str(tsv), "--manifest", str(manifest)])
        self.assertEqual(code, 0)
        self.assertIn("table accepted", out)
        manifest.write_text("Patient_Name\tRun_Name\n9-15\tar-9-15\n9-15\tad-9-15\n9-15\tnd-9-15\n")
        code, out = self.run_main(["--table-only", "--supplied-tsv", str(tsv), "--manifest", str(manifest)])
        self.assertEqual(code, 1)
        self.assertIn("SV12", out)

    def test_patient_without_tumour_rna_run_is_refused(self):
        manifest = self.dir / "samples.tsv"
        tsv = self.dir / "supplied.tsv"
        tsv.write_text("Patient_Name\tVCF\n9-15\t/a.vcf\nPN62\t/a.vcf\n")
        manifest.write_text("Patient_Name\tRun_Name\n9-15\tar_9-15\nPN62\tad-PN62\n")
        rep, _ = chk.check_supplied_tsv(str(tsv), str(manifest))
        self.assertEqual(rep.rules["SV11 patients"][0], 1)
        self.assertIn("PN62 has no tumour RNA run", next(rep.lines()))

    def test_canine_copy_is_this_file(self):
        copy = CLONE_LENS / "canine" / "supplied_vcf_check.py"
        if not copy.exists():
            self.skipTest(f"no development clone at {CLONE_LENS}")
        self.assertEqual(copy.read_bytes(), pathlib.Path(chk.__file__).read_bytes())


if __name__ == "__main__":
    unittest.main()
