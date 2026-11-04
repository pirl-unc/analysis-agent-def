"""Tests that the decision sheet of 2026-10-09, answered on 2026-10-10, is applied.

Reads `lens.canine.config`, `raft_setup/allowed_values.tsv` and
`raft_setup/references_placed_by_hand.tsv`. Where the pinned release v0.1.1 is bound, also
reads its human configuration and its `review_scoring_defaults.yaml`; those tests are
skipped when it is not. Nothing here runs RAFT or Nextflow.
"""

import hashlib
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_assembled_project as cap  # noqa: E402

PROJECT = ROOT / "projects" / "Hess_DH82_Neoantigen_2026"
CTA_LIST = Path("/project/workspace/artifacts/A026_cta_self_gene_list/cta_self_gene_list.txt")
RELEASE = Path("/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.1")
HUMAN_CONFIG = (RELEASE / "workflow-configs" / "lens" / "lens-human" / "lens-human-fastqs"
                / "lens.human.fastqs.config")
REVIEW_YAML = RELEASE / "lenstools" / "src" / "review_scoring_defaults.yaml"
STORE_DOG = Path("/references/canis_lupus_familiaris/ROS_Cfam_1.0")
FOUR_DOG = ("Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116."
            "Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa")

DECIDED = {
    # A2, A3: the NO_CANINE_BUILD markers.
    "params.lens$viral$annotate_viruses$oncogenic_viral_metadata_tsv":
        '"${params.ref_dir}/NO_CANINE_BUILD/oncogenic_virus_metadata.tsv"',
    "params.lens$viral$alns_to_viral_integrations$integration_ref":
        '"[\'viral_ref\': \\"${params.ref_dir}/NO_CANINE_BUILD/virus_unmasked.02ec8.fa\\"]"',
    # A1: the human configuration's own value; the file comes from the release.
    "params.lens$lenstools$lenstools_extract_review_evidence$config":
        '"${params.ref_dir}/review_scoring_defaults.yaml"',
    # B3 to B6.
    "params.lens$immuno$peps_and_alleles_to_antigen_stats_second_pass$species": "'dog'",
    "params.lens$onco$reports_to_ranked_reports$ranking_tool": "''",
    "params.lens$qc$bams_to_sample_swap_check$sample_swap_tool": "''",
    "params.lens$lenstools$lenstools_extract_review_evidence$reference_build": '"ROS_Cfam_1.0"',
}


def canine():
    params, skipped = cap.raft_param_lines((PROJECT / "lens.canine.config").read_text())
    return params, skipped


class TestDecisionSheetApplied(unittest.TestCase):
    def test_decided_values_are_in_the_canine_config(self):
        params, skipped = canine()
        self.assertEqual(skipped, [])
        for name, value in DECIDED.items():
            self.assertEqual(params.get(name), value, name)

    def test_every_pep_ref_is_a_bundle_proteome(self):
        # D-210: the SNV and indel stages read the ROS_Cfam_1.0 file build_lens_bundle.sh
        # writes. 2026-10-12: the mutant-peptide filter alone reads the self-filter file;
        # 2026-10-20 (the user's B39 of 2026-10-17): the four-dog one, with the Basenji set.
        params, _ = canine()
        env = (PROJECT / "lens_bundle" / "lens_bundle.env").read_text()
        ros = re.search(r'^BUNDLE_PROTEOME="(.*)"$', env, flags=re.M).group(1)
        three_dog = re.search(r'^SELF_FILTER_PROTEOME="(.*)"$', env, flags=re.M).group(1)
        four_dog = three_dog.replace(".pep.gencode_headers.fa", ".Basenji_breed-1.1-116.pep.gencode_headers.fa")
        self.assertEqual(four_dog, FOUR_DOG)
        pep_refs = {k: v for k, v in params.items() if k.endswith("$pep_ref")}
        self.assertEqual(len(pep_refs), 3)
        for key, value in pep_refs.items():
            want = four_dog if "lenstools_filter_mutant_peptides" in key else ros
            self.assertEqual(value, f'"${{params.ref_dir}}/{want}"', key)

    def test_snpeff_database_is_lens_bundle_2_under_its_sub_dir(self):
        # The user's option (a), 2026-10-19: the database whose transcript names drop the version.
        params, _ = canine()
        self.assertEqual(params["params.lens$annotation$vcfs_to_annotd_snv_indel_filtd_vcfs$annot_tool_ref"],
                         '"${params.ref_dir}/ensembl-116-107-2/ROS_Cfam_1.0.107"')

    @unittest.skipUnless(STORE_DOG.is_dir(), "reference store not bound")
    def test_both_files_are_builds_in_the_store(self):
        self.assertTrue((STORE_DOG / "lens_bundle" / "ensembl-116-107-2" / "snpeff" / "ROS_Cfam_1.0.107"
                         / "snpEffectPredictor.bin").is_file())
        self.assertTrue((STORE_DOG / "lens_bundle" / "ensembl-116-107-2" / "BUILD.yaml").is_file())
        self.assertTrue((STORE_DOG / "proteome" / "ensembl-116-107-1" / FOUR_DOG).is_file())
        self.assertIn(FOUR_DOG, (STORE_DOG / "proteome" / "ensembl-116-107-1" / "BUILD.yaml").read_text())

    def test_neosplice_tool_line_is_removed(self):
        params, _ = canine()
        self.assertNotIn("params.lens$splice$alns_to_splice_variants$splice_var_caller", params)

    def test_viral_markers_stay(self):
        # Requirement 7: the markers stay, and '' is not used to switch the arm off.
        params, _ = canine()
        self.assertIn("NO_CANINE_BUILD/virus_masked_hg38.fa",
                      params["params.lens$viral$alns_to_viruses$viral_ref"])
        self.assertIn("NO_CANINE_BUILD/virus.cds.fa",
                      params["params.lens$viral$unaligned_fqs_to_virdetect_cds_counts$viral_cds_ref"])
        self.assertEqual(params["params.lens$viral$alns_to_viruses$viral_workflow"], "'virdetect'")

    def test_allowed_rows_are_needed_and_not_set_by_the_canine_config(self):
        params, _ = canine()
        allowed = cap.read_allowed(str(PROJECT / "raft_setup" / "allowed_values.tsv"))
        self.assertEqual(len(allowed), 4)
        for (name, value), decided_by in allowed.items():
            self.assertNotIn(name, params, name)
            self.assertRegex(value, cap.HUMAN_RE, f"{name}: the row allows nothing check 4 refuses")
            self.assertIn("2026-10-10", decided_by)

    @unittest.skipUnless(HUMAN_CONFIG.is_file(), "release v0.1.1 not bound")
    def test_allowed_values_are_the_human_configuration_text(self):
        human, _ = cap.raft_param_lines(HUMAN_CONFIG.read_text())
        allowed = cap.read_allowed(str(PROJECT / "raft_setup" / "allowed_values.tsv"))
        for name, value in allowed:
            self.assertEqual(human.get(name), value, name)

    @unittest.skipUnless(HUMAN_CONFIG.is_file(), "release v0.1.1 not bound")
    def test_decided_names_exist_in_the_human_configuration(self):
        human, _ = cap.raft_param_lines(HUMAN_CONFIG.read_text())
        for name in DECIDED:
            self.assertIn(name, human)

    def test_hand_placed_record_names_the_review_file_md5(self):
        rows = (PROJECT / "raft_setup" / "references_placed_by_hand.tsv").read_text().splitlines()
        header = rows[0].split("\t")
        record = {r.split("\t")[0]: dict(zip(header, r.split("\t"))) for r in rows[1:]}
        self.assertEqual(set(record), {"lab_store", "dummy_file", "review_scoring_defaults.yaml",
                                       "cta_self_gene_list.txt"})
        self.assertEqual(record["review_scoring_defaults.yaml"]["md5"],
                         "5ac7a73f876f8498c5f73b29c4544d1a")
        self.assertEqual(record["dummy_file"]["md5"], hashlib.md5(b"").hexdigest())
        self.assertEqual(record["cta_self_gene_list.txt"]["sha256"],
                         "432208f0e43a7f51bde0825f72c28acea33e24c0a43fe8e6b15db7f93b036f2e")

    @unittest.skipUnless(CTA_LIST.is_file(), "the Hess project is not bound")
    def test_hand_placed_cta_list_matches_the_project_file(self):
        rows = (PROJECT / "raft_setup" / "references_placed_by_hand.tsv").read_text().splitlines()
        header = rows[0].split("\t")
        record = {r.split("\t")[0]: dict(zip(header, r.split("\t"))) for r in rows[1:]}
        data = CTA_LIST.read_bytes()
        self.assertEqual(record["cta_self_gene_list.txt"]["md5"], hashlib.md5(data).hexdigest())
        self.assertEqual(record["cta_self_gene_list.txt"]["sha256"], hashlib.sha256(data).hexdigest())
        self.assertTrue(all(line and "\t" not in line for line in data.decode().split("\n")[:-1]))

    def test_cta_arm_names_the_placed_list_and_the_decided_threshold(self):
        params, _ = cap.raft_param_lines((PROJECT / "lens.canine.config").read_text())
        self.assertEqual(params["params.lens$neos$selfs_to_neos$cta_self_gene_list"],
                         '"${params.ref_dir}/cta_self_gene_list.txt"')
        self.assertEqual(params["params.lens$neos$selfs_to_neos$lenstools_filter_expressed_self_parameters"],
                         "'-p 50 --exclude-zeros'")

    def test_affinity_threshold_is_the_users_500_nm(self):
        # The user, 2026-10-17: the cut the Hess project applies to its own scoring.
        params, _ = cap.raft_param_lines((PROJECT / "lens.canine.config").read_text())
        self.assertEqual(params["params.lens$lenstools$lenstools_annotate_pmhcs$binding_affinity_threshold"],
                         "500")

    @unittest.skipUnless(REVIEW_YAML.is_file(), "release v0.1.1 not bound")
    def test_review_file_checksums_match_the_release(self):
        rows = (PROJECT / "raft_setup" / "references_placed_by_hand.tsv").read_text().splitlines()
        row = next(r.split("\t") for r in rows if r.startswith("review_scoring_defaults.yaml\t"))
        data = REVIEW_YAML.read_bytes()
        self.assertEqual(row[3], hashlib.md5(data).hexdigest())
        self.assertEqual(row[4], hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    unittest.main()
