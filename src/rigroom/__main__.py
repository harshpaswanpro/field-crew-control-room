"""rigroom plan | check | close | study | report | prepare"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from . import desk, report, shifts, study


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    p = argparse.ArgumentParser(prog="rigroom", description="Run a field crew's day from one desk.")
    p.add_argument("--root", type=Path, default=Path.cwd())
    p.add_argument("--day", type=Path, help="folder with the day's CSV files (default: data/sample_day)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan", help="check the day before anyone leaves")
    c = sub.add_parser("check", help="who to call now, with a message for each")
    c.add_argument("--at", type=int, required=True, choices=shifts.CHECKS)
    sub.add_parser("close", help="the closing report: usable hours, reasons for lost hours, kit still out")
    sub.add_parser("study", help="compare the calling rules on real days")
    sub.add_parser("report", help="write the results, chart, workbook and page")
    q = sub.add_parser("prepare", help="rebuild data/shifts.csv.gz from the original files")
    q.add_argument("file", nargs="+", help="City=path, such as Yantai=delivery_yt.parquet")
    x = p.parse_args(argv)
    try:
        cfg = report.config(x.root)
        if x.cmd in ("plan", "check", "close"):
            day = desk.load(x.day or x.root / "data" / "sample_day")
        if x.cmd == "plan":
            r = desk.plan(day, cfg["day"])
            for o in r["officers"]:
                print(f"{o['officer']:<10}{o['area']:<14}{o['planned']:g} of {o['target']:g} hours   {', '.join(o['jobs'])}")
            print("\nFix before they leave:" if r["todo"] else "\nReady to go.")
            for t in r["todo"]:
                print("-", t)
        elif x.cmd == "check":
            for r in desk.check(day, cfg["day"], x.at):
                print(f"{'CALL' if r['call'] else '':<6}{r['officer']:<10}{r['done']:>4g} of {r['target']:g} hours   {r['status']}")
                if r["call"]:
                    print(f"      {r['message']}")
        elif x.cmd == "close":
            print(desk.close(day, cfg["day"])["message"])
        elif x.cmd == "study":
            r = study.run(shifts.load(x.root / "data" / "shifts.csv.gz", cfg["study"]["enough"]), cfg["study"])
            for city, v in r["cities"].items():
                print(f"\n{city}: {v['days']:,} days in {v['teams']:,} teams, {v['short']:,} fell short. Random calls would find {r['guess']:.0%}")
                print(f"{'':<34}" + "".join(f"{h + ':00':>8}" for h in v["checks"]))
                for k, name in study.RULES.items():
                    print(f"{name:<34}" + "".join(f"{t[k]['share']:>8.0%}" for t in v["checks"].values()))
        elif x.cmd == "report":
            s = report.write(x.root)
            t = s["study"]["cities"]["All"]["checks"]["15"]
            logging.info("%s days. At 15:00: smallest share finds %.0f%%, quiet the longest %.0f%%", f"{s['rows']:,}", 100 * t["share"]["share"], 100 * t["quiet"]["share"])
        else:
            files = {}
            for f in x.file:
                city, eq, path = f.partition("=")
                if not eq:
                    raise ValueError(f"cannot read {f!r}. Write City=path")
                files[city] = Path(path)
            logging.info("saved %s days", f"{shifts.prepare(files, x.root / 'data' / 'shifts.csv.gz'):,}")
    except (ValueError, FileNotFoundError) as err:
        logging.error("%s", err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
