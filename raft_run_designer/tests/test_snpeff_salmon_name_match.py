"""Tests for tools/snpeff_salmon_name_match.py. Run: python3 -m pytest tests

The unit tests write a small quant.sf and VCFs by hand and work the expected counts out
beside each one. The run tests read lens_01 run silly_kirch's own filter inputs through the
read-only bind and expect what the run's filter logged (threshold, 0 kept) and the counts of
2026-10-19 with the version removed (86 and 40 for clone 9-15, 87 and 40 for PN62); they are
skipped where the run directory is not bound.
"""
import pathlib
import tempfile
import os
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import snpeff_salmon_name_match as nm  # noqa: E402

HEADER = "##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"


def ann(*entries):
    """ANN entries as snpEff writes them: allele|effect|impact|gene|gene_id|type|feature|..."""
    return ",".join("A|missense_variant|MODERATE|G|ENSCAFG1|%s|%s|protein_coding" % e for e in entries)


def vcf(path, records):
    path.write_text(HEADER + "".join("%s\t%s\t.\tT\tA\t.\tPASS\tDP=1;ANN=%s\n" % r for r in records))
    return str(path)


@pytest.fixture
def quant(tmp_path):
    # log2(TPM + 1): T1 0, T2 1, T3 2, T4 3, T5 4. Percentile 50 of [0, 1, 2, 3, 4] is 2,
    # so T3, T4 and T5 are expressed.
    rows = [("T1", 0), ("T2", 1), ("T3", 3), ("T4", 7), ("T5", 15)]
    path = tmp_path / "quant.sf"
    path.write_text("Name\tLength\tEffectiveLength\tTPM\tNumReads\n"
                    + "".join("%s\t100\t90\t%s\t1\n" % r for r in rows))
    return str(path)


def run(capsys, *args):
    status = nm.main(list(args))
    return status, capsys.readouterr().out


def test_percentile_matches_numpy_linear():
    assert nm.percentile([0, 1, 2, 3, 4], 50) == 2
    assert nm.percentile([0, 1, 2, 3], 75) == pytest.approx(2.25)
    assert nm.percentile([5], 90) == 5


def test_versioned_names_match_nothing_and_are_reported(tmp_path, quant, capsys):
    records = vcf(tmp_path / "v.vcf", [("1", "10", ann(("transcript", "T3.1"))), ("1", "20", ann(("transcript", "T4.2")))])
    status, out = run(capsys, "--records", records, "--quant", quant, "--percentile", "50")
    assert "kept positions 0" in out
    assert "transcripts named 2, in quant.sf as written 0" in out
    assert "NOT IN quant.sf: 2, first T3.1" in out
    assert status == 1


def test_strip_version_keeps_expressed_positions_only(tmp_path, quant, capsys):
    records = vcf(tmp_path / "v.vcf", [
        ("1", "10", ann(("transcript", "T3.1"))),                         # expressed
        ("1", "20", ann(("transcript", "T1.1"), ("transcript", "T5.3"))),  # second entry expressed
        ("1", "30", ann(("transcript", "T2.1"))),                         # below the threshold
    ])
    status, out = run(capsys, "--records", records, "--quant", quant, "--percentile", "50",
                      "--strip-version", "--expect-kept", "2")
    assert "kept positions 2" in out
    assert "in quant.sf as written 4" in out
    assert status == 0


def test_two_alleles_at_one_position_count_once(tmp_path, quant, capsys):
    path = tmp_path / "v.vcf"
    path.write_text(HEADER + "1\t10\t.\tT\tA\t.\tPASS\tANN=%s\n1\t10\t.\tT\tC\t.\tPASS\tANN=%s\n"
                    % (ann(("transcript", "T3")), ann(("transcript", "T4"))))
    _, out = run(capsys, "--records", str(path), "--quant", quant, "--percentile", "50")
    assert "records 2, positions 1" in out
    assert "kept positions 1" in out


def test_an_intergenic_entry_is_not_a_missing_transcript(tmp_path, quant, capsys):
    records = vcf(tmp_path / "v.vcf", [("1", "10", ann(("transcript", "T3"), ("intergenic_region", "ENSCAFG1-ENSCAFG2")))])
    status, out = run(capsys, "--records", records, "--quant", quant, "--percentile", "50")
    assert "transcripts named 1, in quant.sf as written 1" in out
    assert status == 0


def test_expect_kept_not_met_fails(tmp_path, quant, capsys):
    records = vcf(tmp_path / "v.vcf", [("1", "10", ann(("transcript", "T3")))])
    status, out = run(capsys, "--records", records, "--quant", quant, "--percentile", "50", "--expect-kept", "2")
    assert "EXPECTED 2 kept positions" in out
    assert status == 1


def test_annotated_supplies_the_ann_of_the_records(tmp_path, quant, capsys):
    records = vcf(tmp_path / "old.vcf", [("1", "10", ann(("transcript", "T3.1")))])
    new = vcf(tmp_path / "new.vcf", [("1", "10", ann(("transcript", "T3"))), ("1", "99", ann(("transcript", "T5")))])
    status, out = run(capsys, "--records", records, "--annotated", new, "--compare", records,
                      "--quant", quant, "--percentile", "50", "--expect-kept", "1")
    assert "records 1, positions 1" in out
    assert "differs from %s other than by the version: 0" % records in out
    assert status == 0


def test_compare_catches_a_change_beyond_the_name(tmp_path, quant, capsys):
    old = vcf(tmp_path / "old.vcf", [("1", "10", ann(("transcript", "T3.1")))])
    new = tmp_path / "new.vcf"
    new.write_text(HEADER + "1\t10\t.\tT\tA\t.\tPASS\tANN=A|synonymous_variant|LOW|G|ENSCAFG1|transcript|T3|protein_coding\n")
    status, out = run(capsys, "--records", old, "--annotated", str(new), "--compare", old,
                      "--quant", quant, "--percentile", "50")
    assert "other than by the version: 1" in out
    assert status == 1


def test_a_record_missing_from_the_annotation_is_refused(tmp_path, quant):
    records = vcf(tmp_path / "old.vcf", [("1", "10", ann(("transcript", "T3")))])
    new = vcf(tmp_path / "new.vcf", [("1", "11", ann(("transcript", "T3")))])
    with pytest.raises(SystemExit, match="not in"):
        nm.main(["--records", records, "--annotated", new, "--quant", quant])


# silly_kirch's four filter tasks: (task directory, SnpSift output's task, Salmon task,
# threshold the filter logged, kept with the version removed).
# The run is the project's own; LENS_ASSEMBLY names its assembled project, and unset the cases skip.
RUN = pathlib.Path(os.environ.get("LENS_ASSEMBLY", "/nonexistent/LENS_ASSEMBLY_unset")) / "work"
TASKS = [
    ("9-15", "snvs", "a8/b7998102abcfeb3f69b7198ee580b2", "e2/492c73044af22ab845cdf047237514", 2.383331981536431, 86),
    ("9-15", "indels", "f7/b11bb11a25d3d360605767f3c0fe00", "e2/492c73044af22ab845cdf047237514", 2.383331981536431, 40),
    ("PN62", "snvs", "0e/248e20f6a5720affb44ecdb07c2936", "6b/ddd092f429f11fc9ddf210dd12d291", 2.3041120403560593, 87),
    ("PN62", "indels", "b3/91d65c25a2d2dab7c3a4bb236ce997", "6b/ddd092f429f11fc9ddf210dd12d291", 2.3041120403560593, 40),
]


@pytest.mark.skipif(not RUN.is_dir(), reason="lens_01 run directory not bound")
@pytest.mark.parametrize("clone,kind,sfilt,salmon,threshold,kept", TASKS)
def test_silly_kirch_counts(capsys, clone, kind, sfilt, salmon, threshold, kept):
    prefix = "Hess_DH82_Neoantigen_2026-%s-ar-%s" % (clone, clone)
    records = str(RUN / sfilt / ("%s.supplied_som_vars.annot.sfilt.%s.vcf" % (prefix, kind)))
    quant = str(RUN / salmon / ("%s.quant.sf" % prefix))
    _, out = run(capsys, "--records", records, "--quant", quant)
    assert "threshold %r" % threshold in out
    assert "kept positions 0" in out
    status, out = run(capsys, "--records", records, "--quant", quant, "--strip-version", "--expect-kept", str(kept))
    assert status == 0, out
