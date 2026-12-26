"""One working day for the coordinator: morning plan, calls at each check, and the closing report."""
from __future__ import annotations

import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

NEEDS = {
    "officers": ("officer", "area", "target_hours", "past_short"),
    "jobs": ("officer", "business", "task", "place", "operator", "hours", "status"),
    "updates": ("hour", "officer", "hours_done", "last_update", "status"),
    "recordings": ("officer", "business", "place", "operator", "hours", "check"),
    "losses": ("officer", "hours", "reason"),
    "kit": ("kit", "kind", "officer", "out", "back", "condition"),
}
NUMBERS = {"target_hours", "past_short", "hours", "hours_done", "hour"}
BLOCKED = ("stuck", "business cancelled", "no update")
REASONS = ("Business said no", "Rig or card fault", "Travel or late start", "Task not real work", "Failed quality check", "Over the variety limit")


def load(folder: Path) -> dict[str, list[dict]]:
    day = {}
    for name, cols in NEEDS.items():
        with (folder / f"{name}.csv").open(encoding="utf-8-sig", newline="") as f:
            rd = csv.DictReader(f)
            if gone := set(cols) - set(rd.fieldnames or ()):
                raise ValueError(f"{name}.csv has no column called {', '.join(sorted(gone))}")
            rows = []
            for n, r in enumerate(rd, 2):
                r = {k: (r[k] or "").strip() for k in cols}
                for k in NUMBERS & set(cols):
                    try:
                        r[k] = float(r[k])
                    except ValueError:
                        raise ValueError(f"{name}.csv line {n}: {k} should be a number, not {r[k]!r}") from None
                    if r[k] < 0:
                        raise ValueError(f"{name}.csv line {n}: {k} is below zero")
                rows.append(r)
        day[name] = rows
    known = {r["officer"] for r in day["officers"]}
    if len(known) != len(day["officers"]):
        raise ValueError("officers.csv lists someone twice")
    if any(r["target_hours"] == 0 for r in day["officers"]):
        raise ValueError("officers.csv: every target must be above zero")
    for name in ("jobs", "updates", "recordings", "losses", "kit"):
        if strange := {r["officer"] for r in day[name]} - known - {""}:
            raise ValueError(f"{name}.csv names someone who is not in officers.csv: {', '.join(sorted(strange))}")
    if strange := {r["reason"] for r in day["losses"]} - set(REASONS):
        raise ValueError(f"losses.csv has a reason I do not know: {', '.join(sorted(strange))}. Use one of: {', '.join(REASONS)}")
    return day


def backups_needed(jobs: int, fall_through: float, sure: float) -> int:
    """Fewest spare businesses so that cancellations are covered on `sure` of days. Spares can cancel too."""
    if not 0 <= fall_through < 1 or not 0 < sure < 1:
        raise ValueError("fall_through must be from 0 up to 1, and sure between 0 and 1")
    n = jobs
    while sum(math.comb(n, k) * (1 - fall_through) ** k * fall_through ** (n - k) for k in range(jobs, n + 1)) < sure:
        n += 1
    return n - jobs


def countable(rows: list[dict], cfg: dict) -> tuple[list[float], float]:
    """Hours that count after the variety limits, in the order they were recorded, and hours lost to the limits."""
    person, place, out, over = defaultdict(float), defaultdict(float), [], 0.0
    for r in rows:
        ok = min(r["hours"], cfg["max_hours_per_operator"] - person[r["operator"]], cfg["max_hours_per_place"] - place[r["place"]])
        ok = max(0.0, ok)
        person[r["operator"]] += ok
        place[r["place"]] += ok
        out.append(ok)
        over += r["hours"] - ok
    return out, over


def plan(day: dict, cfg: dict) -> dict:
    jobs = [j for j in day["jobs"] if j["status"] == "confirmed"]
    spare = [j for j in day["jobs"] if j["status"] == "backup"]
    todo, rows = [], []
    for o in day["officers"]:
        mine = [j for j in jobs if j["officer"] == o["officer"]]
        hours = sum(j["hours"] for j in mine)
        rows.append({"officer": o["officer"], "area": o["area"], "target": o["target_hours"], "planned": hours, "jobs": [f"{j['business']}: {j['task']}" for j in mine]})
        if hours < o["target_hours"]:
            todo.append(f"{o['officer']} has {hours:g} of {o['target_hours']:g} hours planned. Give them a backup business before they leave.")
    counts, _ = countable(jobs, cfg)
    for who in dict.fromkeys(j["operator"] for j, ok in zip(jobs, counts, strict=True) if ok < j["hours"]):
        j = next(j for j in jobs if j["operator"] == who)
        lost = sum(x["hours"] - ok for x, ok in zip(jobs, counts, strict=True) if x["operator"] == who)
        todo.append(f"{j['officer']}: {lost:g} hours at {j['business']} would not count, because of the variety limits. Film another person or place.")
    need = backups_needed(len(jobs), cfg["fall_through"], cfg["sure"])
    if len(spare) < need:
        todo.append(f"{len(spare)} backup businesses for {len(jobs)} jobs. You need {need} to be {cfg['sure']:.0%} sure nobody sits idle.")
    good = sum(k["kind"] == "rig" and k["condition"] == "ok" for k in day["kit"])
    if good < len(rows):
        todo.append(f"Only {good} rigs work, for {len(rows)} officers.")
    return {"officers": rows, "jobs": len(jobs), "backups": len(spare), "backups_needed": need, "todo": todo}


def check(day: dict, cfg: dict, hour: int) -> list[dict]:
    """Who to call now: anyone blocked, then by past record at 11:00 and by share of target after that (see the study)."""
    now = {u["officer"]: u for u in day["updates"] if u["hour"] == hour}
    if not now:
        raise ValueError(f"no updates for {hour}:00")
    rows = []
    for o in day["officers"]:
        u = now.get(o["officer"])
        share = u["hours_done"] / o["target_hours"] if u else 0.0
        rows.append({"officer": o["officer"], "done": u["hours_done"] if u else 0.0, "target": o["target_hours"], "share": round(share, 3), "status": u["status"] if u else "no update",
                     "last": u["last_update"] if u else "", "past": o["past_short"], "finished": share >= 1})
    rows.sort(key=lambda r: (r["finished"], r["status"] not in BLOCKED, -r["past"] if hour < 13 else r["share"], r["officer"]))
    for i, r in enumerate(rows):
        r["call"] = i < cfg["calls_per_check"] and not r["finished"]
        r["message"] = message(r, hour) if r["call"] else ""
    return rows


def message(r: dict, hour: int) -> str:
    left = r["target"] - r["done"]
    ask = {"stuck": "What is blocking you? Send me a photo of the rig and I will sort it out.", "business cancelled": "I am sending you a backup business now. Can you head there?",
           "no update": "Where are you now, and is the rig recording?", "travelling": "How many minutes until you start recording?"}.get(r["status"], "Is anything slowing you down? I can bring a backup business closer.")
    return f"Hi {r['officer']}, it is {hour}:00 and you have {r['done']:g} of {r['target']:g} hours, so {left:g} to go. {ask}"


def close(day: dict, cfg: dict) -> dict:
    rows = day["recordings"]
    good = [r for r in rows if r["check"] == "ok"]
    counts, over = countable(good, cfg)
    target = sum(o["target_hours"] for o in day["officers"])
    lost = Counter()
    for r in day["losses"]:
        lost[r["reason"]] += r["hours"]
    lost["Failed quality check"] += sum(r["hours"] for r in rows if r["check"] != "ok")
    lost["Over the variety limit"] += over
    usable = sum(counts)
    who = []
    for o in day["officers"]:
        ok = sum(c for r, c in zip(good, counts, strict=True) if r["officer"] == o["officer"])
        who.append({"officer": o["officer"], "target": o["target_hours"], "recorded": sum(r["hours"] for r in rows if r["officer"] == o["officer"]), "usable": ok})
    used = [k for k in day["kit"] if k["officer"]]
    missing = [{"kit": k["kit"], "officer": k["officer"], "out": k["out"]} for k in used if not k["back"]]
    faulty = [{"kit": k["kit"], "officer": k["officer"], "fault": k["condition"]} for k in day["kit"] if k["condition"] != "ok"]
    out = {"target": target, "recorded": sum(r["hours"] for r in rows), "usable": usable, "unexplained": round(target - usable - sum(lost.values()), 2),
           "lost": {k: v for k, v in lost.most_common() if v}, "officers": who, "kit_out": len(used), "kit_back": len(used) - len(missing), "missing": missing, "faulty": faulty}
    out["message"] = closing_note(out)
    return out


def closing_note(c: dict) -> str:
    lines = [f"Day closed: {c['usable']:g} usable hours of {c['target']:g} planned ({c['usable'] / c['target']:.0%}).", "Hours lost: " + ", ".join(f"{k.lower()} {v:g}" for k, v in c["lost"].items()) + "."]
    if c["unexplained"]:
        lines.append(f"{c['unexplained']:g} hours have no reason yet.")
    lines.append(f"Kit: {c['kit_back']} of {c['kit_out']} items back." + (" Still out: " + ", ".join(f"{m['kit']} ({m['officer']})" for m in c["missing"]) + "." if c["missing"] else ""))
    if c["faulty"]:
        lines.append("To repair: " + ", ".join(f"{f['kit']} ({f['fault']})" for f in c["faulty"]) + ".")
    return "\n".join(lines)
