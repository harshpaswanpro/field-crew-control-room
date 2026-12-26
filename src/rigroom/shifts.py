"""Real field days: how much of the day's target each person had finished at every check."""
from __future__ import annotations

import csv
import gzip
import io
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

CHECKS = (11, 13, 15, 17)
END = 19
FIELDS = ["city", "officer", "area", "date", "target", *(f"done_{h}" for h in (*CHECKS, END)), *(f"last_{h}" for h in CHECKS)]


@dataclass
class Shift:
    city: str
    officer: int
    area: int
    date: str
    target: int
    done: dict[int, int]
    last: dict[int, int | None]  # minute of the day of the latest finished stop
    short: bool = False
    past: float = 0.0  # how often this person fell short before today
    usual: dict[int, float] = field(default_factory=dict)  # what they usually finish after each check

    def share(self, hour: int) -> float:
        return self.done[hour] / self.target


def load(path: Path, enough: float = 0.9) -> list[Shift]:
    out, seen = [], set()
    with gzip.open(path, "rt", encoding="utf8", newline="") as f:
        for n, r in enumerate(csv.DictReader(f), 2):
            done = {h: int(r[f"done_{h}"]) for h in (*CHECKS, END)}
            target, steps = int(r["target"]), list(done.values())
            if target <= 0 or steps != sorted(steps) or steps[-1] > target:
                raise ValueError(f"{path.name} line {n}: the counts do not add up")
            key = (r["city"], r["officer"], r["date"])
            if key in seen:
                raise ValueError(f"{path.name} line {n}: {key} is there twice")
            seen.add(key)
            last = {h: int(r[f"last_{h}"]) if r[f"last_{h}"] else None for h in CHECKS}
            out.append(Shift(r["city"], int(r["officer"]), int(r["area"]), r["date"], target, done, last, done[END] < enough * target))
    if not out:
        raise ValueError(f"{path.name} is empty")
    return history(out)


def history(shifts: list[Shift], pull: int = 5, recent: int = 20) -> list[Shift]:
    """Add what was known about each person before that day. Nothing from the same day or later is used."""
    days: dict[tuple, list[Shift]] = defaultdict(list)
    for s in shifts:
        days[s.city, s.date].append(s)
    after: dict[tuple, list[int]] = defaultdict(list)
    short: dict[tuple, list[int]] = defaultdict(list)
    city: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
    for (c, _), team in sorted(days.items()):
        for s in team:
            bad, n = city[c, "short"]
            mine = short[c, s.officer]
            s.past = (sum(mine) + pull * (bad + 1) / (n + 2)) / (len(mine) + pull)
            for h in CHECKS:
                total, k = city[c, h]
                mine = after[c, s.officer, h][-recent:]
                s.usual[h] = (sum(mine) + pull * (total / k if k else 12)) / (len(mine) + pull)
        for s in team:
            short[c, s.officer].append(s.short)
            city[c, "short"][0] += s.short
            city[c, "short"][1] += 1
            for h in CHECKS:
                rest = s.done[END] - s.done[h]
                after[c, s.officer, h].append(rest)
                city[c, h][0] += rest
                city[c, h][1] += 1
    return shifts


def prepare(files: dict[str, Path], out: Path, least: int = 20) -> int:
    """Cut the original LaDe-D files down to one row per person and day. Needs duckdb."""
    import duckdb

    rows: list[tuple] = []
    with duckdb.connect() as c:
        for city, path in sorted(files.items()):
            at = ", ".join(f"count(*) filter (where d < day + interval {h} hour)" for h in (*CHECKS, END))
            last = ", ".join(f"max(date_diff('minute', day, d)) filter (where d < day + interval {h} hour)" for h in CHECKS)
            rows += c.execute(f"""
                with t as (select courier_id, region_id,
                    strptime('2022-' || accept_time, '%Y-%m-%d %H:%M:%S') a, strptime('2022-' || delivery_time, '%Y-%m-%d %H:%M:%S') d, date_trunc('day', a)::timestamp as day
                  from read_parquet(?)),
                s as (select courier_id, day, mode(region_id) region_id, count(*) n, {at}, {last}
                  from t where hour(a) < 15 group by courier_id, day having count(*) >= ?)
                select ? city, dense_rank() over (order by hash(courier_id)) officer, dense_rank() over (order by region_id) area,
                  strftime(day, '%Y-%m-%d'), columns(* exclude (courier_id, day, region_id)) from s order by city, day, area, officer""", [str(path), least, city]).fetchall()
    text = io.StringIO()
    w = csv.writer(text, lineterminator="\n")
    w.writerow(FIELDS)
    w.writerows(["" if v is None else v for v in r] for r in rows)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(gzip.compress(text.getvalue().encode("utf8"), 9, mtime=0))
    return len(rows)
