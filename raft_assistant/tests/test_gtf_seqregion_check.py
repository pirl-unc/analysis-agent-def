"""Tests for tools/gtf_seqregion_check.py. Run: python3 -m unittest discover -s tests"""
import gzip
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import gtf_seqregion_check as chk  # noqa: E402

FAI = "1\t1000\t3\t60\t61\n2\t500\t1100\t60\t61\nMT\t100\t1700\t60\t61\n"
GTF = ("#!genome-build ROS_Cfam_1.0\n"
       "1\tensembl\tgene\t10\t900\t.\t+\t.\tgene_id \"g1\";\n"
       "1\tensembl\texon\t10\t1000\t.\t+\t.\tgene_id \"g1\";\n"
       "2\tensembl\tgene\t1\t400\t.\t-\t.\tgene_id \"g2\";\n")


class GtfSeqregionCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        self.fai = self.dir / "g.fa.fai"
        self.fai.write_text(FAI)

    def tearDown(self):
        self.tmp.cleanup()

    def gtf(self, text, gz=True):
        path = self.dir / ("a.gtf.gz" if gz else "a.gtf")
        if gz:
            with gzip.open(path, "wt") as fo:
                fo.write(text)
        else:
            path.write_text(text)
        return str(path)

    def test_agreeing_pair_passes(self):
        self.assertEqual(chk.main([self.gtf(GTF), str(self.fai)]), 0)

    def test_plain_gtf_is_read(self):
        self.assertEqual(chk.main([self.gtf(GTF, gz=False), str(self.fai)]), 0)

    def test_feature_ending_exactly_at_length_is_not_overrun(self):
        extents, _ = chk.read_gtf_extents(self.gtf(GTF))
        self.assertEqual(extents["1"], (2, 1000))
        self.assertEqual(chk.compare(extents, chk.read_fai(self.fai)), ([], []))

    def test_region_absent_from_index_fails(self):
        text = GTF + "chr3\tensembl\tgene\t1\t5\t.\t+\t.\tgene_id \"g3\";\n"
        extents, _ = chk.read_gtf_extents(self.gtf(text))
        missing, overrun = chk.compare(extents, chk.read_fai(self.fai))
        self.assertEqual((missing, overrun), (["chr3"], []))
        self.assertEqual(chk.main([self.gtf(text), str(self.fai)]), 1)

    def test_feature_past_length_fails(self):
        text = GTF + "2\tensembl\texon\t450\t501\t.\t-\t.\tgene_id \"g2\";\n"
        extents, _ = chk.read_gtf_extents(self.gtf(text))
        self.assertEqual(chk.compare(extents, chk.read_fai(self.fai)), ([], [("2", 501, 500)]))
        self.assertEqual(chk.main([self.gtf(text), str(self.fai)]), 1)

    def test_header_is_kept_and_not_counted(self):
        extents, header = chk.read_gtf_extents(self.gtf(GTF))
        self.assertEqual(header, ["#!genome-build ROS_Cfam_1.0"])
        self.assertNotIn("#!genome-build ROS_Cfam_1.0", extents)


if __name__ == "__main__":
    unittest.main()
