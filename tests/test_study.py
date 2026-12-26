import pytest

from rigroom import study
from rigroom.shifts import CHECKS, END, Shift


def one(officer, done, last=600, past=0.0, usual=5.0, target=10, city="A", date="d"):
    return Shift(city, officer, 1, date, target, {**dict.fromkeys(CHECKS, done), END: done}, dict.fromkeys(CHECKS, last), done < 9, past, dict.fromkeys(CHECKS, usual))


def test_each_rule_looks_at_its_own_column():
    a, b, c, d = one(1, 2), one(2, 5, last=400), one(3, 5, past=0.9), one(4, 5, usual=0)
    team = [a, b, c, d]
    first = {r: study.order(r, team, 15)[0].officer for r in study.RULES}
    assert first == {"share": 1, "quiet": 2, "past": 3, "gap": 4}


def test_finished_people_are_never_first():
    done, slow = one(1, 9, last=300, past=1.0), one(2, 8, last=899)
    for rule in study.RULES:
        assert study.order(rule, [done, slow], 15)[0] is slow


def test_unknown_rule():
    with pytest.raises(ValueError, match="no rule"):
        study.worry("luck", one(1, 1), 11)


def test_teams_stay_in_one_city_and_day(rows):
    groups = study.teams(rows, 8)
    assert all(len(t) == 8 and len({(s.city, s.date) for s in t}) == 1 for t in groups)
    assert len({id(s) for t in groups for s in t}) == 8 * len(groups)


def test_a_perfect_rule_gains_and_an_equal_rule_does_not():
    groups = [[one(1, 2, date=str(i)), one(2, 9, date=str(i))] for i in range(20)]
    best = study.spread(groups, [1] * 20, [0] * 20)
    assert best["points"] == best["low"] == best["high"] == 100
    assert study.spread(groups, [1] * 20, [1] * 20)["points"] == 0
