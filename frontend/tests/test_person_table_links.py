from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PERSON_TABLE = ROOT / "src" / "components" / "PersonTable.tsx"


def test_person_name_links_to_filtered_viewpoints():
    source = PERSON_TABLE.read_text()
    assert 'href={`/signals?person_id=${person.id}`}' in source
    assert 'aria-label={`View viewpoints from ${person.name}`}' in source


def test_person_table_exposes_learning_classification():
    source = PERSON_TABLE.read_text()
    assert "Learning track" in source
    assert "Learning tags" in source
    assert "Region" in source
    assert "trackLabels[person.primary_track]" in source
    assert "tagLabels[tag]" in source
    assert "regionLabels[person.region]" in source
