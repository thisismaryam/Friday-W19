"""The pass rules themselves, with made-up answers (no model, no network)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_cases  # noqa: E402


def test_every_case_has_a_pass_rule():
    cases = json.loads((ROOT / "tests" / "cases.json").read_text())
    assert len(cases) >= 15 and all(c["check"] for c in cases)


def test_a_rule_passes_and_fails():
    check = {"called": "add_task", "title": "milk"}
    called = [{"name": "add_task", "ok": True}]
    assert run_cases.failures(check, "Saved.", called, [{"title": "buy milk", "done": False}]) == []
    assert run_cases.failures(check, "Saved.", [], []) != []


def test_a_cant_case():
    check = {"no_tools": True, "reply_any": ["can't"]}
    assert run_cases.failures(check, "I can\u2019t do that.", [], []) == []
    assert run_cases.failures(check, "Booked!", [], []) != []
