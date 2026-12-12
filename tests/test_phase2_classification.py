"""Exercise distinctions between country affiliations and cross-border co-authorship."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from prepare_publications import prepare_work  # noqa: E402

DEVELOPMENT = {"NG": "developing", "BR": "developing", "US": "developed"}


def author(position, *countries):
    return {"author_position": position, "countries": list(countries)}


def row_for_nigeria(*authors):
    work = {
        "id": "https://openalex.org/W1", "publication_year": 2024, "type": "conference-paper",
        "topics": [{"subfield": {"id": "https://openalex.org/subfields/1702"}}],
        "primary_topic": {"subfield": {"id": "https://openalex.org/subfields/1707"}},
        "authorships": list(authors),
    }
    reason, result = prepare_work(work, 2024, {"NG"}, DEVELOPMENT)
    assert reason is None
    publication, _, links = result
    return publication, links[0]


def test_dual_affiliation_on_one_author_without_cross_border_coauthor():
    _, focal = row_for_nigeria(author("first", "NG", "US"))
    assert focal["collaboration"] == "north_south"
    assert focal["single_author_multinational_only"]
    assert not focal["confirmed_cross_border_coauthorship"]
    assert focal["first_author_local_inclusive"] is True
    assert focal["first_author_local_exclusive"] is False


def test_mixed_partners_and_outside_sample_fraction():
    work, focal = row_for_nigeria(author("first", "NG"), author("middle", "BR"), author("last", "US"))
    assert focal["mixed_north_south_partners"]
    assert focal["confirmed_cross_border_coauthorship"]
    assert focal["fractional_credit"] == 1 / 3
    assert focal["first_author_local_exclusive"] is True
    assert work["ai_primary"] and work["ai_expanded"] and not work["ai_strict"]


def test_unresolved_affiliations_are_unknown_unless_a_northern_partner_is_established():
    for other in ((), ("BR",), ("XK",)):
        _, focal = row_for_nigeria(author("first", "NG"), author("middle", *other), author("last"))
        assert focal["collaboration"] == "unknown"
    _, focal = row_for_nigeria(author("first", "NG"), author("middle", "US"), author("last"))
    assert focal["collaboration"] == "north_south"


def test_missing_first_author_country_is_nullable():
    work, focal = row_for_nigeria(author("first"), author("middle", "NG"), author("last", "BR"))
    assert work["first_author_status"] == "country_missing"
    assert focal["confirmed_cross_border_coauthorship"]
    assert focal["first_author_local_inclusive"] is None
    assert focal["first_author_local_exclusive"] is None


def test_domestic_and_translator_without_position():
    _, focal = row_for_nigeria(author("first", "NG"), author(None))
    assert focal["collaboration"] == "domestic"
    assert focal["fractional_credit"] == 1
    assert not focal["confirmed_cross_border_coauthorship"]
