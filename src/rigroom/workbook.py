"""The coordinator's Excel file. Type in the yellow cells; who to call, totals and missing kit are formulas."""
from __future__ import annotations

from pathlib import Path

from .desk import BLOCKED, REASONS

HOURS = (11, 13, 15, 17)


def write(day: dict, cfg: dict, path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    head, pale = PatternFill("solid", fgColor="B5421B"), PatternFill("solid", fgColor="FFF3D1")
    wb = Workbook()
    ws = wb.active
    ws.title = "Checks"
    cols = ["Officer", "Area", "Target hours", "Fell short before"]
    for h in HOURS:
        cols += [f"Hours by {h}:00", "Blocked?", f"Call at {h}:00?"]
    ws.append(cols)
    n = len(day["officers"]) + 1
    now = {(u["officer"], int(u["hour"])): u for u in day["updates"]}
    calls = cfg["calls_per_check"]
    for i, o in enumerate(day["officers"], 2):
        row = [o["officer"], o["area"], o["target_hours"], o["past_short"]]
        for k, h in enumerate(HOURS):
            c, b = get_column_letter(5 + 3 * k), get_column_letter(6 + 3 * k)
            # blocked people first, then past record at the first check and share of target after that; ties go to the higher row
            mine, column = (f"1-D{i}", f"1-$D$2:$D${n}") if h < 13 else (f"{c}{i}/C{i}", f"{c}$2:{c}${n}/$C$2:$C${n}")
            mine, column = f"({mine}-10*({b}{i}=\"Yes\"))", f"({column}-10*({b}$2:{b}${n}=\"Yes\"))"
            ahead = f"SUMPRODUCT(({c}$2:{c}${n}<$C$2:$C${n})*(({column}<{mine})+({column}={mine})*(ROW({c}$2:{c}${n})<ROW())))"
            u = now.get((o["officer"], h))
            row += [u["hours_done"] if u else None, "Yes" if not u or u["status"] in BLOCKED else None, f'=IF({c}{i}>=C{i},"Done",IF({ahead}<{calls},"Call",""))']
        ws.append(row)
    ws.append(["Team", None, f"=SUM(C2:C{n})", None] + [x for k in range(4) for x in (f"=SUM({get_column_letter(5 + 3 * k)}2:{get_column_letter(5 + 3 * k)}{n})", None, None)])

    kit = wb.create_sheet("Kit")
    kit.append(["Item", "Kind", "Given to", "Out", "Back", "Condition", "Status"])
    for i, k in enumerate(day["kit"], 2):
        kit.append([k["kit"], k["kind"], k["officer"] or None, k["out"] or None, k["back"] or None, k["condition"], f'=IF(F{i}<>"ok","Repair",IF(C{i}="","On the shelf",IF(E{i}="","STILL OUT","Back")))'])
    last = len(day["kit"]) + 1

    rec = wb.create_sheet("Recordings")
    rec.append(["Officer", "Business", "Kind of place", "Person filmed", "Hours", "Quality check", "Hours that count"])
    end = 60
    rows = day["recordings"]
    for i in range(2, end + 1):
        r = rows[i - 2] if i - 2 < len(rows) else None
        lim = f'IF(OR(E{i}="",F{i}<>"ok"),0,MAX(0,MIN(E{i},{cfg["max_hours_per_operator"]}-SUMIF(D$1:D{i - 1},D{i},G$1:G{i - 1}),{cfg["max_hours_per_place"]}-SUMIF(C$1:C{i - 1},C{i},G$1:G{i - 1}))))'
        rec.append(([r["officer"], r["business"], r["place"], r["operator"], r["hours"], r["check"]] if r else [None] * 6) + ["=" + lim])

    loss = wb.create_sheet("Lost hours")
    loss.append(["Officer", "Hours", "Reason"])
    for r in day["losses"]:
        loss.append([r["officer"], r["hours"], r["reason"]])

    out = wb.create_sheet("Closing report")
    out.append(["Closing report", "Hours"])
    out.append(["Planned", f"=SUM(Checks!C2:C{n})"])
    out.append(["Recorded", f"=SUM(Recordings!E2:E{end})"])
    out.append(["Usable", f"=SUM(Recordings!G2:G{end})"])
    for k in REASONS:
        extra = {"Failed quality check": f'+SUMIF(Recordings!F2:F{end},"<>ok",Recordings!E2:E{end})', "Over the variety limit": f'+SUMIF(Recordings!F2:F{end},"ok",Recordings!E2:E{end})-SUM(Recordings!G2:G{end})'}.get(k, "")
        out.append([f"Lost: {k.lower()}", f"=SUMIF('Lost hours'!C2:C{end},\"{k}\",'Lost hours'!B2:B{end}){extra}"])
    m = 4 + len(REASONS)
    out.append(["No reason given yet", f"=ROUND(B2-B4-SUM(B5:B{m}),2)"])
    out.append(["Kit still out", f'=COUNTIFS(Kit!C2:C{last},"<>",Kit!E2:E{last},"")'])
    out.append(["Kit to repair", f'=COUNTIF(Kit!G2:G{last},"Repair")'])

    def choose(sheet, items, cells):
        d = DataValidation(type="list", formula1='"' + ",".join(items) + '"', allow_blank=True)
        sheet.add_data_validation(d)
        d.add(cells)

    for col in "FILO":
        choose(ws, ("Yes",), f"{col}2:{col}{n}")
    choose(loss, REASONS, f"C2:C{end}")
    choose(rec, ("ok", "camera tilted", "lens covered", "hands not visible", "wrong task"), f"F2:F{end}")
    yellow = [*((ws, f"{a}2:{b}{n}") for a, b in ("EF", "HI", "KL", "NO")), (kit, f"C2:F{last}"), (rec, f"A2:F{end}"), (loss, f"A2:C{end}")]
    for sheet, area in yellow:
        for row in sheet[area]:
            for c in row:
                c.fill = pale
    for r in range(2, n + 1):
        ws.cell(r, 4).number_format = "0%"
    for sheet, widths in ((ws, (14, 16, 10, 12, *(10, 9, 10) * 4)), (kit, (12, 8, 12, 9, 9, 18, 14)), (rec, (12, 20, 16, 14, 8, 18, 12)), (loss, (14, 9, 26)), (out, (32, 10))):
        for i, w in enumerate(widths, 1):
            sheet.column_dimensions[get_column_letter(i)].width = w
        for c in sheet[1]:
            c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), head, Alignment(wrap_text=True, vertical="center")
        sheet.freeze_panes = "B2"
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
