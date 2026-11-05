"""A DOI, a URL and a literature id carry digits that are not a claim's numbers."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import validate_claims  # noqa: E402


def test_a_doi_s_digits_are_not_numbers():
    text = ("Agarwalla 2020, Adv Healthc Mater, doi 10.1002/adhm.202000275; "
            "Kapitza 2021, Mol Ther Methods Clin Dev, doi 10.1016/j.omtm.2021.09.019.")
    assert validate_claims.numbers(text) == {"2020", "2021"}


def test_a_url_and_a_pmid_carry_no_numbers():
    text = "See https://example.org/report/4471 and PMID 40866699 for the method."
    assert validate_claims.numbers(text) == set()


def test_a_quoted_value_beside_a_doi_still_counts():
    text = "The ratio is 0.96 (doi 10.1002/adhm.202000275), in 1,469 cells."
    assert validate_claims.numbers(text) == {"0.96", "1469"}
