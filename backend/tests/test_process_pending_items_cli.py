from pathlib import Path
import importlib.util


SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "process_pending_items.py"
SPEC = importlib.util.spec_from_file_location("process_pending_items", SCRIPT_PATH)
assert SPEC is not None
process_pending_items = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(process_pending_items)


def test_parse_statuses_includes_default_pending_statuses() -> None:
    args = type("Args", (), {"include_not_relevant": False})()

    assert process_pending_items.statuses_to_process(args) == ["new", "failed"]


def test_parse_statuses_can_include_not_relevant_for_reprocessing() -> None:
    args = type("Args", (), {"include_not_relevant": True})()

    assert process_pending_items.statuses_to_process(args) == ["new", "failed", "not_relevant"]


def test_parse_args_supports_refreshing_existing_cards(monkeypatch) -> None:
    monkeypatch.setattr(
        process_pending_items.sys,
        "argv",
        ["process_pending_items.py", "--refresh-existing-cards", "--limit", "25"],
    )

    args = process_pending_items.parse_args()

    assert args.refresh_existing_cards is True
    assert args.limit == 25


def test_parse_args_supports_screening_existing_raw_items(monkeypatch) -> None:
    monkeypatch.setattr(
        process_pending_items.sys,
        "argv",
        ["process_pending_items.py", "--screen-existing-raw-items", "--limit", "25"],
    )

    args = process_pending_items.parse_args()

    assert args.screen_existing_raw_items is True
    assert args.limit == 25
