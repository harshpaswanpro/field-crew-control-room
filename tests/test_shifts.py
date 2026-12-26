import gzip

import pytest

from rigroom import shifts
from rigroom.shifts import CHECKS, END, FIELDS


def save(tmp_path, *lines):
    path = tmp_path / "x.csv.gz"
    path.write_bytes(gzip.compress("\n".join([",".join(FIELDS), *lines]).encode()))
    return path


def test_real_days_add_up(rows):
    assert len(rows) == 18109
    for s in rows:
        steps = [s.done[h] for h in (*CHECKS, END)]
        assert steps == sorted(steps) and steps[-1] <= s.target
        assert s.short == (s.done[END] < 0.9 * s.target)


def test_last_stop_is_before_the_check(rows):
    for s in rows:
        for h in CHECKS:
            assert (s.last[h] is None) == (s.done[h] == 0)
            assert s.last[h] is None or s.last[h] < h * 60


@pytest.mark.parametrize("line", ["A,1,1,2022-01-01,10,5,4,6,7,8,600,700,800,900", "A,1,1,2022-01-01,10,1,2,3,4,11,600,700,800,900", "A,1,1,2022-01-01,0,0,0,0,0,0,,,,"])
def test_bad_counts_are_refused(tmp_path, line):
    with pytest.raises(ValueError, match="line 2"):
        shifts.load(save(tmp_path, line))


def test_same_day_twice_is_refused(tmp_path):
    line = "A,1,1,2022-01-01,10,1,2,3,4,5,600,700,800,900"
    with pytest.raises(ValueError, match="twice"):
        shifts.load(save(tmp_path, line, line))


def test_past_record_never_sees_today(tmp_path):
    """Changing how a day ends must not change what was known that morning."""
    first = "A,1,1,2022-01-01,10,1,2,3,4,{},600,700,800,900"
    second = "A,1,1,2022-01-02,10,1,2,3,4,{},600,700,800,900"
    good, bad = (shifts.load(save(tmp_path, first.format(5), second.format(e))) for e in (10, 4))
    assert [s.past for s in good] == [s.past for s in bad]
    assert [s.usual for s in good] == [s.usual for s in bad]
    changed = shifts.load(save(tmp_path, first.format(10), second.format(10)))
    assert changed[1].past < good[1].past
