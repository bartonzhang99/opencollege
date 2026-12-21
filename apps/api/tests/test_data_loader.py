from src.data.catalog import INSTITUTIONS, KB_SOURCES, MAJORS, PATHWAYS
from src.data.gold_cache import set_gold_serving_cache
from src.data.loader import load_community_colleges, load_universities
from src.data.root import resolve_data_root
from src.modules.application_plan.data.plan_catalog import SCHOOLS
from src.modules.transfer_tracker.data.articulation_catalog import CAMPUSES, COMMUNITY_COLLEGES


def test_data_root_contains_yaml_overrides() -> None:
    root = resolve_data_root()
    assert (root / "overrides" / "universities" / "uc-berkeley" / "profile.yaml").is_file()
    assert (root / "overrides" / "community-colleges" / "de-anza" / "profile.yaml").is_file()
    assert (root / "schemas" / "profile.schema.json").is_file()


def test_modular_manifests_cover_seeded_catalogs() -> None:
    set_gold_serving_cache(None)
    universities = load_universities()
    colleges = load_community_colleges()
    assert "stanford" in universities
    assert "uc-irvine" in universities
    assert "foothill" in colleges
    assert [item.id for item in INSTITUTIONS][:4] == ["uc-berkeley", "ucla", "ucsd", "uc-davis"]
    assert PATHWAYS[0].collegeId == "de-anza"
    assert MAJORS[0].id == "computer-science"
    assert KB_SOURCES[0]["id"] == "uc-apply"
    from src.modules.application_plan.data.plan_catalog import list_schools

    assert list_schools()[0]["id"] == "uc-berkeley"
    assert SCHOOLS[0]["id"] == "uc-berkeley"
    assert COMMUNITY_COLLEGES[0]["id"] == "de-anza"
    assert CAMPUSES[0]["id"] == "uc-berkeley"
