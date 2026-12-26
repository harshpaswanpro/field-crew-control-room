import shutil

import pytest

from rigroom import desk


def test_backups_cover_the_day():
    assert desk.backups_needed(10, 0, 0.95) == 0
    assert desk.backups_needed(1, 0.5, 0.9) == 3  # four tries leave a 1 in 16 chance of nobody
    assert desk.backups_needed(20, 0.2, 0.95) > desk.backups_needed(20, 0.1, 0.95)
    with pytest.raises(ValueError):
        desk.backups_needed(5, 1, 0.95)


def test_variety_limits_stop_counting():
    rows = [{"operator": "T1", "place": "shop", "hours": 1.5}, {"operator": "T1", "place": "shop", "hours": 1.5}, {"operator": "T2", "place": "shop", "hours": 2}]
    assert desk.countable(rows, {"max_hours_per_operator": 2, "max_hours_per_place": 3}) == ([1.5, 0.5, 1], 2)


def test_blocked_people_are_called_first(day, cfg):
    for hour in (11, 13, 15, 17):
        rows = desk.check(day, cfg["day"], hour)
        assert sum(r["call"] for r in rows) <= cfg["day"]["calls_per_check"]
        assert not any(r["call"] and r["finished"] for r in rows)
        blocked = [r["status"] in desk.BLOCKED for r in rows if not r["finished"]]
        assert blocked == sorted(blocked, reverse=True)
        assert all(r["officer"] in r["message"] for r in rows if r["call"])


def test_someone_with_no_update_is_blocked(day, cfg):
    day["updates"] = [u for u in day["updates"] if (u["hour"], u["officer"]) != (15, "Asha")]
    row = next(r for r in desk.check(day, cfg["day"], 15) if r["officer"] == "Asha")
    assert row["status"] == "no update" and row["call"]


def test_the_closing_report_adds_up(day, cfg):
    c = desk.close(day, cfg["day"])
    assert c["target"] == pytest.approx(c["usable"] + sum(c["lost"].values()) + c["unexplained"])
    assert sum(o["usable"] for o in c["officers"]) == pytest.approx(c["usable"])
    assert c["kit_out"] - c["kit_back"] == len(c["missing"]) == 3
    assert all(m["kit"] in c["message"] for m in c["missing"])


@pytest.mark.parametrize(("name", "old", "new", "why"), [
    ("jobs.csv", "Asha,", "Zed,", "not in officers"),
    ("updates.csv", "11,Asha,1.5", "11,Asha,lots", "should be a number"),
    ("losses.csv", "Business said no", "Bad luck", "do not know"),
    ("officers.csv", "target_hours", "hours", "no column"),
])
def test_bad_files_are_named(root, tmp_path, name, old, new, why):
    folder = tmp_path / "day"
    shutil.copytree(root / "data" / "sample_day", folder)
    f = folder / name
    text = f.read_text(encoding="utf8")
    assert old in text
    f.write_text(text.replace(old, new, 1), encoding="utf8")
    with pytest.raises(ValueError, match=why):
        desk.load(folder)
