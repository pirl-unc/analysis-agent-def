"""Tests for tools/agretopicity_check.py. Run: python3 -m pytest tests

The unit tests build a patient directory by hand: SNV windows in the format
lenstools_make_snv_peptides_context writes, and a base report whose agretopicity columns are
right, then each test spoils one thing and expects the check that names it.

The integration test runs the canine immuno module's own extract_germline_counterparts and
add_agreto_metadata from the development clone under the release's Nextflow on the same
windows, and expects the check, which derives each counterpart by another key, to find
nothing in what they wrote. Skipped when the clone or Nextflow is not reachable.
"""
import os
import pathlib
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import agretopicity_check as chk  # noqa: E402

CLONE_MODULES = pathlib.Path("/proj/bgvincentlab/users/dbortone/workflows_dev/repo/modules")
RELEASE_BIN = pathlib.Path("/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.4/env/venv/bin")
REPO = pathlib.Path(__file__).resolve().parents[1]

# A missense SNV at window index 10, M to W, on chr5:1000 in ENSCAFT1.
GERMLINE = "ACDEFGHIKLMNPQRSTVWYA"
MUTANT = "ACDEFGHIKLWNPQRSTVWYA"
MD5 = "0123456789abcde"
COORDS, TX = "5:1000", "ENSCAFT00000000001"

MT_FA = (f">{MD5}\n;antigen_source:SNV variant_coords:{COORDS} snv_variant_position_in_cds:31 "
         f"transcript_id:{TX} variant_ref_allele:A variant_alt_allele:T variant_type:missense "
         f"snv_mut_aa_pos:10 pep_context:{MUTANT} nt_context:NA\n{MUTANT}\n")
WT_FA = (f">{MD5}\n;SRC:SNV VARIANT_POS:{COORDS} TRANSCRIPT:{TX} REF:A ALT:T VARIANT_TYPE:missense "
         f"PROTEIN_CONTEXT:NA GENOMIC_CONTEXT:NA\n{GERMLINE}\n")

AFF = "mhcflurry_2.1.1.aff"   # as R's read.csv renames mhcflurry_2.1.1-aff in the report
COLS = ["allele", "peptide", AFF, "antigen_source", "variant_coords", "transcript_id",
        "agreto_counterpart_peptide", "mhcflurry_agreto_mutant_aff_nm", "mhcflurry_agreto_counterpart_aff_nm",
        "mhcflurry_agreto_proportion", "mhcflurry_agreto_status"]
GOOD = [
    ["DLA-88*508:01", "GHIKLWNPQ", "50", "SNV", COORDS, TX, "GHIKLMNPQ", "50", "450", "0.9", "COMPUTED"],
    ["DLA-88*508:01", "ACDEFGHIK", "200", "SNV", COORDS, TX, "ACDEFGHIK", "200", "200", "0.5", "COMPUTED"],
    ["DLA-88*508:01", "HIKLWNPQR", "80", "SNV", COORDS, TX, "HIKLMNPQR", "80", "NA", "NA", "COUNTERPART_SCORE_MISSING"],
    ["DLA-88*508:01", "KLWNPQRST", "40", "SNV", "5:2000", TX, "NA", "40", "NA", "NA", "SNV_WINDOW_MISSING"],
    ["DLA-88*508:01", "FSLWKRVTA", "60", "INDEL", "5:3000", TX, "NA", "60", "NA", "1", "BY_CONVENTION_NO_COUNTERPART_INDEL"],
    ["DLA-88*508:01", "MLAELLPKV", "80", "CTA/SELF", "NA", "NA", "MLAELLPKV", "80", "80", "0.5", "SELF_PEPTIDE"],
    ["DLA-88*508:01", "KVAELLPKM", "120", "ERV", "NA", "NA", "NA", "120", "NA", "1", "BY_CONVENTION_NO_COUNTERPART_ERV"],
    ["DLA-88*508:01", "SLLTEVETP", "NA", "CTA/SELF", "NA", "NA", "SLLTEVETP", "NA", "NA", "NA", "MUTANT_SCORE_MISSING"],
]


def patient(tmp, rows, cols=COLS):
    snv = tmp / "ar-9-15" / "lenstools_make_snv_peptides"
    rep = tmp / "ar-9-15" / "lenstools_make_lens_report"
    snv.mkdir(parents=True)
    rep.mkdir(parents=True)
    (snv / "D-9-15-ar-9-15.mt_aa.fa").write_text(MT_FA)
    (snv / "D-9-15-ar-9-15.wt_aa.fa").write_text(WT_FA)
    (rep / "D-9-15-ar-9-15.lens-v1.9.2.base_report.tsv").write_text(
        "\n".join("\t".join(r) for r in [cols] + rows) + "\n")
    return tmp


def run(tmp, capsys):
    code = chk.main([str(tmp)])
    return code, capsys.readouterr().out


def spoil(index, column, value):
    rows = [list(r) for r in GOOD]
    rows[index][COLS.index(column)] = value
    return rows


def test_a_right_report_has_no_finding(tmp_path, capsys):
    code, out = run(patient(tmp_path, GOOD), capsys)
    assert code == 0, out
    assert out.rstrip().endswith("0 finding(s)")
    assert "COMPUTED 2" in out and "SELF_PEPTIDE 1" in out and "BY_CONVENTION_NO_COUNTERPART_ERV 1" in out


@pytest.mark.parametrize("rows,check", [
    (spoil(0, "mhcflurry_agreto_proportion", "0.1"), 1),          # the ratio's inverse direction
    (spoil(0, "mhcflurry_agreto_mutant_aff_nm", "55"), 1),
    (spoil(0, AFF, "51"), 2),
    (spoil(0, "agreto_counterpart_peptide", "GHIKLANPQ"), 3),
    (spoil(1, "mhcflurry_agreto_counterpart_aff_nm", "210"), 1),
    (spoil(3, "variant_coords", COORDS), 5),                       # the windows do give a counterpart
    (spoil(4, "mhcflurry_agreto_proportion", "NA"), 6),
    (spoil(6, "mhcflurry_agreto_status", "BY_CONVENTION_NO_COUNTERPART_INDEL"), 6),
    (spoil(5, "mhcflurry_agreto_proportion", "1"), 8),                # the old convention for a self peptide
    (spoil(5, "mhcflurry_agreto_status", "BY_CONVENTION_NO_COUNTERPART_CTA_SELF"), 8),
    (spoil(5, "mhcflurry_agreto_counterpart_aff_nm", "81"), 8),
    (spoil(5, "agreto_counterpart_peptide", "NA"), 8),
    (spoil(5, AFF, "90"), 8),
    (spoil(7, AFF, "75"), 8),                                         # scored, yet called missing
    (spoil(2, "mhcflurry_agreto_proportion", "0.7"), 7),
    (spoil(2, "mhcflurry_agreto_status", "WT_MATCH_FOUND"), 7),
])
def test_each_spoiled_value_is_found_by_its_check(tmp_path, capsys, rows, check):
    code, out = run(patient(tmp_path, rows), capsys)
    assert code == 1
    assert f"finding, check {check}:" in out, out


def test_a_counterpart_equal_to_its_peptide_needs_equal_affinities(tmp_path, capsys):
    rows = spoil(1, "mhcflurry_agreto_counterpart_aff_nm", "200.5")
    rows[1][COLS.index("mhcflurry_agreto_proportion")] = repr(200.5 / 400.5)
    code, out = run(patient(tmp_path, rows), capsys)
    assert code == 1 and "finding, check 4:" in out and "check 1" not in out, out


def test_a_report_without_the_columns_is_a_finding(tmp_path, capsys):
    cols = COLS[:6]
    code, out = run(patient(tmp_path, [r[:6] for r in GOOD], cols), capsys)
    assert code == 1 and "finding, check 0:" in out


def test_usage(capsys):
    assert chk.main([]) == 2
    assert chk.main(["--help"]) == 2


@pytest.mark.skipif(not (CLONE_MODULES.is_dir() and (RELEASE_BIN / "nextflow").exists()),
                    reason="development clone or release Nextflow not reachable")
def test_the_modules_output_passes_the_check(tmp_path, capsys):
    farm = tmp_path / "modules"
    farm.mkdir()
    for kind in ("tools", "subworkflows", "workflows"):
        for module in sorted((CLONE_MODULES / kind).iterdir()):
            if module.is_dir() and not (farm / module.name).exists():
                (farm / module.name).symlink_to(module)
    (tmp_path / "D-9-15-ar-9-15.mt_aa.fa").write_text(MT_FA)
    (tmp_path / "D-9-15-ar-9-15.wt_aa.fa").write_text(WT_FA)
    header = ["pos", "allele", "peptide", "identity", "mhcflurry_2.1.1-aff", "antigen_source", "variant_coords", "transcript_id"]
    pmhcs = [["0", "DLA-88*508:01", "GHIKLWNPQ", MD5, "50", "SNV", COORDS, TX],
             ["0", "DLA-88*508:01", "ACDEFGHIK", MD5, "200", "SNV", COORDS, TX],
             ["0", "DLA-88*508:01", "HIKLWNPQR", MD5, "80", "SNV", COORDS, TX],
             ["0", "DLA-88*508:01", "FSLWKRVTA", "fedcba987654321", "60", "INDEL", "5:3000", TX],
             ["0", "DLA-88*508:01", "MLAELLPKV", "00000000000000f", "80", "CTA/SELF", "NA", "NA"]]
    (tmp_path / "pmhcs.tsv").write_text("\n".join("\t".join(r) for r in [header] + pmhcs) + "\n")
    scores = [["identity", "peptide", "allele", "mhcflurry_2.1.1-aff"],
              ["GHIKLMNPQ", "GHIKLMNPQ", "DLA-88*508:01", "450"], ["ACDEFGHIK", "ACDEFGHIK", "DLA-88*508:01", "200"]]
    (tmp_path / "scores.tsv").write_text("\n".join("\t".join(r) for r in scores) + "\n")
    (tmp_path / "main.nf").write_text(f"""
include {{ extract_germline_counterparts; add_agreto_metadata }} from '{farm}/immuno/immuno.nf'
workflow {{
  extract_germline_counterparts(Channel.of(tuple('9-15', 'ar-9-15', 'D', file("${{launchDir}}/pmhcs.tsv"),
    [file("${{launchDir}}/D-9-15-ar-9-15.mt_aa.fa"), file("${{launchDir}}/D-9-15-ar-9-15.wt_aa.fa")])))
  add_agreto_metadata(extract_germline_counterparts.out.counterparts.map{{ it[0..5] + [["${{launchDir}}/scores.tsv"]] }})
  add_agreto_metadata.out.pmhcs_with_agretos.subscribe{{ t -> t[3].copyTo(file("${{launchDir}}/agreto.tsv")) }}
}}
""")
    env = dict(os.environ, NXF_OFFLINE="true", NXF_WORK=str(tmp_path / "work"),
               NXF_HOME=os.environ.get("NXF_HOME", str(REPO / "scratch" / "nxf_home")),
               PATH=f"{RELEASE_BIN}:{os.environ['PATH']}")
    for var in ("JAVA_HOME", "NXF_JAVA_HOME", "NXF_VER"):
        env.pop(var, None)
    proc = subprocess.run(["nextflow", "-q", "run", "main.nf"], cwd=tmp_path, capture_output=True, text=True, env=env)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    # The report as lenstools_remove_empty_columns leaves it: pos and identity dropped, '-' read as '.'.
    lines = (tmp_path / "agreto.tsv").read_text().splitlines()
    cols = lines[0].split("\t")
    keep = [i for i, c in enumerate(cols) if c not in ("pos", "identity")]
    report = ["\t".join(lines[0].split("\t")[i].replace("-", ".") for i in keep)]
    report += ["\t".join(line.split("\t")[i] for i in keep) for line in lines[1:]]
    pdir = tmp_path / "patient"
    snv = pdir / "ar-9-15" / "lenstools_make_snv_peptides"
    snv.mkdir(parents=True)
    shutil.copy(tmp_path / "D-9-15-ar-9-15.mt_aa.fa", snv)
    shutil.copy(tmp_path / "D-9-15-ar-9-15.wt_aa.fa", snv)
    (pdir / "ar-9-15" / "D-9-15-ar-9-15.lens-v1.9.2.base_report.tsv").write_text("\n".join(report) + "\n")
    code, out = run(pdir, capsys)
    assert code == 0, out
    assert "COMPUTED 2" in out and "COUNTERPART_SCORE_MISSING 1" in out and "BY_CONVENTION_NO_COUNTERPART_INDEL 1" in out
    assert "SELF_PEPTIDE 1" in out
