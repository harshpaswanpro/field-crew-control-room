import json

import openpyxl
import pytest

from rigroom import report
from rigroom.__main__ import main


@pytest.fixture(scope="module")
def fresh(root):
    return report.summary(root)


def same(a, b):
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(map(same, a, b))
    return a == pytest.approx(b, abs=1e-6) if isinstance(a, float) else a == b


def test_saved_results_are_current(root, fresh):
    saved = json.loads((root / "reports" / "summary.json").read_text(encoding="utf8"))
    assert same(json.loads(json.dumps(fresh)), saved)


def test_the_headline(fresh):
    t = fresh["study"]["cities"]["All"]["checks"]
    assert t["15"]["share"]["share"] > t["15"]["quiet"]["share"] > fresh["study"]["guess"]
    assert t["15"]["gain"]["low"] > 0
    assert t["11"]["past"]["share"] == max(t["11"][r]["share"] for r in fresh["rules"])


def test_every_game_day_can_be_won(fresh):
    for d in fresh["days"]:
        assert len(d["people"]) == 8 and sum(p["short"] for p in d["people"]) == 3
        assert all(len(set(p)) == 3 for r in d["picks"].values() for p in r.values())


def test_the_page_carries_its_data(root):
    page = (root / "docs" / "index.html").read_text(encoding="utf8")
    assert "/*DATA*/null" not in page and '"rows":18109' in page
    assert "<script src" not in page and "https://" not in page


def test_the_workbook_has_formulas(root):
    wb = openpyxl.load_workbook(root / "reports" / "day_sheet.xlsx")
    assert wb.sheetnames == ["Checks", "Kit", "Recordings", "Lost hours", "Closing report"]
    assert any(str(c.value).startswith("=") for ws in wb for r in ws for c in r)


def test_commands(root, capsys, tmp_path):
    for cmd in (["plan"], ["check", "--at", "15"], ["close"]):
        assert main(["--root", str(root), *cmd]) == 0
    text = capsys.readouterr().out
    assert "Fix before they leave" in text and "CALL" in text and "Day closed" in text
    assert main(["--root", str(root), "--day", str(tmp_path), "plan"]) == 1
