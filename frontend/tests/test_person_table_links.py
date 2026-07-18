from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PERSON_TABLE = ROOT / "src" / "components" / "PersonTable.tsx"


def test_person_name_links_to_filtered_viewpoints():
    source = PERSON_TABLE.read_text()
    assert 'href={`/?person_id=${person.id}`}' in source
    assert 'aria-label={`View viewpoints from ${person.name}`}' in source
