"""Whether tools/lens01_v015_signs.py tells a correct first v0.1.5 run of lens_01 from the runs
that went wrong before it: on a stand-in run directory built with every sign right, then with one
sign broken at a time. Also reads the real v0.1.4 rerun extravagant_faraday, read-only, where the
run directory is bound: its four filter counts are right and its missing peptides are named.
Run: python3 -m unittest discover -s tests
"""
import io
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import lens01_v015_signs as signs  # noqa: E402

SCRATCH = REPO / "scratch"
REAL = pathlib.Path("/project/raft/lens_01")
DS = "Hess_DH82_Neoantigen_2026"
HEADER = "task_id\thash\tnative_id\tname\tstatus\texit\tsubmit\tduration\trealtime\n"
IDS = {"9-15": 6, "PN62": 5}


def task(h, name, clone, status="COMPLETED"):
    return f"1\t{h}\t1\tmanifest_to_lens:{name} ({DS}/{clone}/ar-{clone})\t{status}\t0\t-\t-\t-\n"


class StandIn(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.tmp = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH, prefix="v015_signs_"))
        self.root = self.tmp / "lens_01"
        self.proj = self.root / "projects" / "lens_01"
        logs = self.proj / "logs"
        (logs / ".nextflow").mkdir(parents=True)
        (logs / ".nextflow" / "history").write_text(
            "2026-10-21 09:00:00\t2h\tsome_name\tOK\tx\ty\tnextflow run\n")
        log = ["Execution complete -- Goodbye"]
        for c in ("9-15", "PN62"):
            log.append(f"germ_and_som_vars_to_tumor_vars: {DS}/{c}/ar-{c} names no tumour DNA run (ad-); "
                       "its tumour-variant merge is skipped")
        (logs / ".nextflow.log").write_text("\n".join(log) + "\n")
        rows = [HEADER]
        rows.append("1\taa/000001\t1\tmanifest_to_lens:alns_to_viruses:star_index_virus (virus_masked_hg38.fa)\tFAILED\t104\t-\t-\t-\n")
        rows.append("1\taa/000002\t1\tmanifest_to_lens:x:star_index_virus (virus.cds.fa)\tFAILED\t104\t-\t-\t-\n")
        n = 0
        for c in ("9-15", "PN62"):
            prefix = f"{DS}-{c}-ar-{c}"
            out = self.proj / "outputs" / "samples" / DS / c / f"ar-{c}"
            rows.append(task(f"ab/{c}fus", "procd_fqs_to_fusions:starfusion_mm", c, "FAILED"))
            for kind in ("snvs", "indels"):
                f = out / "lenstools_filter_expressed_variants" / f"{prefix}.supplied_som_vars.annot.sfilt.{kind}.expfilt.vcf"
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text("##h\n#CHROM\n" + "1\t1\n" * signs.FILTER_COUNTS[(c, kind)])
            for arm in ("snv", "indel"):
                n += 1
                h = f"{n:02d}/abcdef"
                rows.append(task(h, f"{arm}s_to_neos:tx_list_to_norm_and_tumor_cds_fastas:lenstools_make_variant_specific_tx_seqs", c))
                d = self.proj / "work" / f"{n:02d}" / "abcdef0123456789"
                (d / "all_var_tx_seqs").mkdir(parents=True)
                for i in range(signs.TX_PAIRS[(c, arm)]):
                    for side in ("tumor", "normal"):
                        (d / "all_var_tx_seqs" / f"{prefix}.ENSCAFT{i // 2:011d}_1_{i}.{side}.fa").write_text(">x\n")
                rows.append(task(f"p{n}/0", f"{arm}s_to_neos:lenstools_make_{arm}_peptides_context", c))
            rows.append(task(f"r{c}/0", "lenstools_make_lens_report", c))
            self_tsv = out / "lenstools_get_self_peptide_read_count" / f"{prefix}.peptide_read_counts.self.tsv"
            self_tsv.parent.mkdir(parents=True)
            peps = list(signs.SELF_REGAINED[c]) + [f"PEP{i}" for i in range(signs.SELF_PAIRS[c] - len(signs.SELF_REGAINED[c]))]
            self_tsv.write_text(f"identity\tpeptide\tallele\t{signs.SHARE_COLUMN}\n"
                                + "".join(f"{signs.SELF_ID}\t{p}\tDLA\t0.95\n" for p in peps)
                                + "0e957807bc589b6\tOTHER\tDLA\t0.1\n")
            mh = out / "mhcflurry"
            mh.mkdir(parents=True)
            body = "".join(f"id{i % IDS[c]},PEPTIDE,DLA\n" for i in range(20))
            work_csv = self.proj / "work" / "mh" / c / f"{prefix}.mhcflurry.version.csv"
            work_csv.parent.mkdir(parents=True)
            work_csv.write_text("mhcflurry 2.1.1\nidentity,peptide,allele\n" + body)
            os.symlink(work_csv, mh / f"{prefix}.mhcflurry.version.csv")  # published as a link
            (mh / f"{prefix}.annot.pmhcs.tsv").write_text("identity\tpeptide\n" + "x\ty\n" * 20)
            (mh / "agretopicity_counterparts").mkdir()
            (mh / "agretopicity_counterparts" / f"{prefix}.mhcflurry.version.csv").write_text(
                "mhcflurry 2.1.1\nidentity,peptide,allele\n" + "c,PEPTIDV,DLA\n" * 3)
            n += 1
            h = f"{n:02d}/abcdef"
            rows.append(task(h, "manifest_to_rna_alns:raw_fqs_to_alns:procd_fqs_to_alns:star_samtools_sort", c))
            sort_dir = self.proj / "work" / f"{n:02d}" / "abcdef0123456789"
            sort_dir.mkdir(parents=True)
            star = out / "star_alignments"
            star.mkdir()
            for suffix in signs.STAR_FILES:
                src = sort_dir / (prefix + suffix)
                src.write_text("bytes\n")
                os.link(src, star / (prefix + suffix))
        (logs / "trace-20261021-1.txt").write_text("".join(rows))
        cap = self.root / "provenance" / "lens_01" / "some_name-20261021T120000Z"
        cap.mkdir(parents=True)
        (cap / "SHA256SUMS").write_text("")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_check(self, *extra):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = signs.main([str(self.root), *extra])
        return code, buf.getvalue()

    def trace(self):
        return self.proj / "logs" / "trace-20261021-1.txt"

    def test_every_sign_right(self):
        code, out = self.run_check()
        self.assertEqual(code, 0, out)
        self.assertIn("0 wrong, 0 not yet", out)
        self.assertNotIn("WRONG", out)

    def test_bcftools_view_task_is_wrong(self):
        with open(self.trace(), "a") as fh:
            fh.write(task("zz/1", "germ_and_som_vars_to_tumor_vars:bcftools_view", "9-15", "FAILED"))
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("WRONG    no bcftools_view: 1", out)
        self.assertIn("WRONG    failures:", out)

    def test_another_failure_is_wrong(self):
        with open(self.trace(), "a") as fh:
            fh.write(task("zz/2", "snvs_to_neos:lenstools_make_snv_peptides_context", "PN62", "FAILED"))
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("lenstools_make_snv_peptides_context x1", out)

    def test_no_transcript_pair_is_wrong(self):
        for d in (self.proj / "work").glob("*/abcdef*/all_var_tx_seqs"):
            shutil.rmtree(d)
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("WRONG    variant transcript sequences, 9-15 snv: 0 tumour/normal pairs", out)

    def test_self_antigen_identifiers_only_is_wrong(self):
        prefix = f"{DS}-9-15-ar-9-15"
        f = self.proj / "work" / "mh" / "9-15" / f"{prefix}.mhcflurry.version.csv"
        f.write_text("mhcflurry 2.1.1\nidentity,peptide,allele\n" + "a,P,D\nb,P,D\nc,P,D\n")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("WRONG    MHCflurry table, 9-15: 3 rows, 3 identifiers", out)

    def test_copy_in_place_of_hard_link_is_wrong(self):
        star = self.proj / "outputs" / "samples" / DS / "PN62" / "ar-PN62" / "star_alignments"
        bam = star / f"{DS}-PN62-ar-PN62.star_aligned.sorted.bam"
        bam.unlink()
        bam.write_text("bytes\n")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("WRONG    star_alignments, PN62: link count 1", out)

    def test_stock_self_read_count_is_wrong(self):
        prefix = f"{DS}-PN62-ar-PN62"
        f = (self.proj / "outputs" / "samples" / DS / "PN62" / "ar-PN62" / "lenstools_get_self_peptide_read_count"
             / f"{prefix}.peptide_read_counts.self.tsv")
        f.write_text("".join(line + "\n" for line in f.read_text().splitlines() if "\tSSKPRLVVPY\t" not in line))
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("WRONG    self-antigen read count, PN62: 121 pairs of 49d67e8617a90d0, 122 expected; "
                      "missing: SSKPRLVVPY", out)
        self.assertIn("right    self-antigen read count, 9-15", out)

    def test_read_share_of_a_window_85_nt_off_is_wrong(self):
        prefix = f"{DS}-9-15-ar-9-15"
        f = (self.proj / "outputs" / "samples" / DS / "9-15" / "ar-9-15" / "lenstools_get_self_peptide_read_count"
             / f"{prefix}.peptide_read_counts.self.tsv")
        f.write_text(f.read_text().replace("\t0.95\n", "\t0.32\n"))
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("WRONG    self-antigen read share, 9-15: median 0.320 over the 60 pairs", out)
        self.assertIn("right    self-antigen read share, PN62: median 0.950 over the 122 pairs", out)
        self.assertIn("right    self-antigen read count, 9-15", out)

    def test_counterparts_table_not_in_its_own_directory_is_wrong(self):
        # v0.1.5 published the counterparts' table over the main one, and made no such directory.
        for c in ("9-15", "PN62"):
            d = self.proj / "outputs" / "samples" / DS / c / f"ar-{c}" / "mhcflurry" / "agretopicity_counterparts"
            d.rename(self.tmp / f"moved_{c}")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("WRONG    counterparts' MHCflurry table, 9-15: no ", out)
        self.assertIn("WRONG    counterparts' MHCflurry table, PN62: no ", out)

    def test_cross_device_link_is_wrong(self):
        with open(self.proj / "logs" / ".nextflow.log", "a") as fh:
            fh.write("Failed to publish file ... [link] Invalid cross-device link\n")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("WRONG    publish by hard link", out)

    def test_no_report_task_is_wrong(self):
        text = self.trace().read_text().replace("lenstools_make_lens_report", "something_else")
        self.trace().write_text(text)
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("WRONG    report stage, 9-15", out)

    def test_missing_capture_is_not_yet(self):
        shutil.rmtree(self.root / "provenance")
        code, out = self.run_check()
        self.assertEqual(code, 0)
        self.assertIn("not yet  provenance capture", out)
        self.assertIn("0 wrong, 1 not yet", out)

    def test_run_still_going_is_not_yet(self):
        h = self.proj / "logs" / ".nextflow" / "history"
        h.write_text(h.read_text().replace("\tOK\t", "\t-\t"))
        code, out = self.run_check()
        self.assertIn("not yet  run ended", out)

    def test_earlier_run_read_from_its_own_files(self):
        h = self.proj / "logs" / ".nextflow" / "history"
        h.write_text(h.read_text() + "2026-10-22 09:00:00\t5m\tlater_name\tERR\tx\ty\tnextflow run\n")
        later = self.proj / "logs" / "trace-20261022-2.txt"
        later.write_text(HEADER + task("zz/1", "annotate_txs", "9-15", "FAILED"))
        os.utime(later, (self.trace().stat().st_mtime + 60,) * 2)
        code, out = self.run_check("--run", "some_name")
        self.assertIn("note     some_name is not the last run (later_name)", out)
        self.assertIn("failed: annotate_txs x1", out)
        code, out = self.run_check("--run", "some_name", "--trace", str(self.trace()),
                                   "--log", str(self.proj / "logs" / ".nextflow.log"),
                                   "--outputs", str(self.proj / "outputs"))
        self.assertEqual(code, 0, out)
        self.assertNotIn("note ", out)


@unittest.skipUnless((REAL / "projects" / "lens_01" / "logs" / ".nextflow" / "history").is_file(),
                     "the lens_01 run directory is not bound here")
class RealRerun(unittest.TestCase):
    """extravagant_faraday, the v0.1.4 rerun, read through the read-only bind."""

    def test_reads_extravagant_faraday(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = signs.main([str(REAL), "--run", "extravagant_faraday", "--map",
                               f"/proj/bgvincentlab/users/dbortone/analyses/{DS}/raft={REAL.parent}",
                               "--trace", str(REAL / "projects/lens_01/logs/trace-20261019-75142154.txt"),
                               "--log", str(REAL / "provenance/lens_01/extravagant_faraday-20261020T010850Z"
                                                   "/nextflow_logs/.nextflow.log"),
                               "--outputs", str(REAL / "outputs.extravagant_faraday")])
        out = buf.getvalue()
        self.assertEqual(code, 1)
        self.assertNotIn("note ", out)
        self.assertIn("trace trace-20261019-75142154.txt", out)
        for c, k, n in (("9-15", "snvs", 86), ("9-15", "indels", 40), ("PN62", "snvs", 87), ("PN62", "indels", 40)):
            self.assertIn(f"right    expression filter, {c} {k}: {n} records", out)
        self.assertIn("WRONG    variant transcript sequences, 9-15 snv: 0 tumour/normal pairs", out)
        self.assertIn("WRONG    MHCflurry table, 9-15: 5106 rows, 3 identifiers", out)
        self.assertIn("WRONG    MHCflurry table, PN62: 3856 rows, 2 identifiers", out)
        self.assertIn("WRONG    no bcftools_view: 2", out)
        # The stock 5' UTR test (lenstools db35832) dropped 1 pair in 9-15 and 6 in PN62.
        self.assertIn("WRONG    self-antigen read count, 9-15: 59 pairs of 49d67e8617a90d0, 60 expected; "
                      "missing: MISSKPRLV", out)
        self.assertIn("WRONG    self-antigen read count, PN62: 116 pairs of 49d67e8617a90d0, 122 expected; "
                      "missing: ISSKPRLVV, MISSKPRLV, VGSEKPLHL, SSKPRLVVPY, AVGSEKPLHL, KAVGSEKPLHL", out)
        # The same stock code read each window 85 nt toward the 5' end.
        self.assertIn("WRONG    self-antigen read share, 9-15: median 0.321 over the 59 pairs", out)
        self.assertIn("WRONG    self-antigen read share, PN62: median 0.281 over the 116 pairs", out)


if __name__ == "__main__":
    unittest.main()
