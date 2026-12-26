"""Work everything out once, then write the results, chart, page and workbook."""
from __future__ import annotations

import json
import random
from pathlib import Path

import yaml

from . import chart, desk, shifts, study, workbook
from .shifts import CHECKS, END


def config(root: Path) -> dict:
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf8"))
    s, d = cfg["study"], cfg["day"]
    if not 0 < s["enough"] <= 1:
        raise ValueError("enough must be between 0 and 1")
    if not 0 < s["calls_per_check"] < s["team_size"] or d["calls_per_check"] < 1:
        raise ValueError("calls_per_check must be at least 1, and smaller than team_size")
    return cfg


def game_days(all_shifts: list, cfg: dict) -> list[dict]:
    """A few real team days for the page, drawn at random from days where 3 of 8 fell short."""
    s = cfg["study"]
    size, calls, enough = s["team_size"], s["calls_per_check"], s["enough"]
    pool = [t for t in study.teams(all_shifts, size) if sum(x.short for x in t) == calls]
    picked = random.Random(cfg["game"]["seed"]).sample(pool, cfg["game"]["days"])
    out = []
    for t in picked:
        out.append({"city": t[0].city, "date": t[0].date, "people": [{"target": x.target, "done": [x.done[h] for h in (*CHECKS, END)], "last": [x.last[h] for h in CHECKS], "past": round(x.past, 3), "short": x.short} for x in t],
                    "picks": {r: {str(h): [t.index(x) for x in study.order(r, t, h, enough)[:calls]] for h in CHECKS} for r in study.RULES}})
    return out


def summary(root: Path) -> dict:
    cfg = config(root)
    data = shifts.load(root / "data" / "shifts.csv.gz", cfg["study"]["enough"])
    day = desk.load(root / "data" / "sample_day")
    return {"rows": len(data), "officers": len({(s.city, s.officer) for s in data}), "short": sum(s.short for s in data), "rules": study.RULES, "study": study.run(data, cfg["study"]), "days": game_days(data, cfg),
            "sample": {"plan": desk.plan(day, cfg["day"]), "checks": {str(h): desk.check(day, cfg["day"], h) for h in CHECKS}, "close": desk.close(day, cfg["day"]), "kit": day["kit"]}}


def write(root: Path) -> dict:
    s, cfg = summary(root), config(root)
    for d in ("reports", "docs", "assets"):
        (root / d).mkdir(exist_ok=True)
    (root / "reports" / "summary.json").write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf8", newline="\n")
    workbook.write(desk.load(root / "data" / "sample_day"), cfg["day"], root / "reports" / "day_sheet.xlsx")
    page = (Path(__file__).parent / "site.html").read_text(encoding="utf8")
    if page.count("/*DATA*/null") != 1:
        raise ValueError("site.html has lost its place for the data")
    slim = json.dumps(s, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (root / "docs" / "index.html").write_text(page.replace("/*DATA*/null", slim), encoding="utf8", newline="\n")
    chart.draw(s, root / "assets" / "checks.png")
    return s
