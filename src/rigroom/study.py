"""Which officers should a coordinator call at each check? Rules compared on real days, in teams of eight."""
from __future__ import annotations

import random
from collections import defaultdict

from .shifts import CHECKS, Shift

RULES = {
    "share": "Smallest share of target done",
    "gap": "Most left, minus their usual pace",
    "past": "Fell short most often before",
    "quiet": "Quiet for the longest",
}


def worry(rule: str, s: Shift, hour: int, enough: float = 0.9) -> float:
    """Higher means call sooner. People who already reached the target go last under every rule."""
    if s.done[hour] >= enough * s.target:
        return float("-inf")
    if rule == "share":
        return -s.share(hour)
    if rule == "gap":
        return enough * s.target - s.done[hour] - s.usual[hour]
    if rule == "past":
        return s.past
    if rule == "quiet":
        return hour * 60 - (s.last[hour] if s.last[hour] is not None else 0)
    raise ValueError(f"no rule called {rule!r}")


def order(rule: str, team: list[Shift], hour: int, enough: float = 0.9) -> list[Shift]:
    return sorted(team, key=lambda s: (worry(rule, s, hour, enough), s.officer * 7919 % 1000), reverse=True)


def teams(shifts: list[Shift], size: int) -> list[list[Shift]]:
    """People working the same city on the same day, neighbours together. Leftovers are dropped."""
    days: dict[tuple, list[Shift]] = defaultdict(list)
    for s in shifts:
        days[s.city, s.date].append(s)
    out = []
    for _, day in sorted(days.items()):
        day.sort(key=lambda s: (s.area, s.officer))
        out += [day[i:i + size] for i in range(0, len(day) - size + 1, size)]
    return out


def found(groups: list[list[Shift]], rule: str, hour: int, calls: int, enough: float) -> list[int]:
    return [sum(s.short for s in order(rule, t, hour, enough)[:calls]) for t in groups]


def run(shifts: list[Shift], cfg: dict) -> dict:
    size, calls, enough = cfg["team_size"], cfg["calls_per_check"], cfg["enough"]
    out = {"team_size": size, "calls": calls, "enough": enough, "guess": calls / size, "cities": {}}
    for city in ("All", *sorted({s.city for s in shifts})):
        g = teams([s for s in shifts if city in ("All", s.city)], size)
        short = sum(s.short for t in g for s in t)
        table = {}
        for h in CHECKS:
            hit = {r: found(g, r, h, calls, enough) for r in RULES}
            table[str(h)] = {r: {"found": sum(v), "share": round(sum(v) / short, 4), "right": round(sum(v) / (calls * len(g)), 4)} for r, v in hit.items()}
            table[str(h)]["gain"] = spread(g, hit["share"], hit["quiet"])
        out["cities"][city] = {"teams": len(g), "days": size * len(g), "short": short, "checks": table}
    return out


def spread(groups: list[list[Shift]], a: list[int], b: list[int], rounds: int = 1000, seed: int = 7) -> dict:
    """Extra short days found by rule a over rule b, in points, with a 95% range from redrawing whole dates."""
    dates: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
    for t, x, y in zip(groups, a, b, strict=True):
        d = dates[t[0].city, t[0].date]
        d[0] += x - y
        d[1] += sum(s.short for s in t)
    rows, rng = list(dates.values()), random.Random(seed)
    draws = []
    for _ in range(rounds):
        pick = rng.choices(rows, k=len(rows))
        draws.append(100 * sum(r[0] for r in pick) / max(1, sum(r[1] for r in pick)))
    draws.sort()
    point = 100 * sum(r[0] for r in rows) / sum(r[1] for r in rows)
    return {"points": round(point, 1), "low": round(draws[int(rounds * 0.025)], 1), "high": round(draws[int(rounds * 0.975) - 1], 1)}
