# Rig Room: who is about to miss the day?

> **Eight people in the field, three calls. Who gets one?** Call those with the least done. That finds 58% of short days. Calling the quiet ones finds 47%.

**You coordinate eight people in the field and have time for three calls. Who gets one?** This project tests four ways to choose on 16,784 real working days. It then turns the best answers into a desk that plans the day, picks the calls, counts the kit back in and writes the closing report.

**[Make the three calls](https://harshpaswanpro.github.io/field-crew-control-room/)** (works on a phone too)

![Tour of the page: choose three cameras, see who missed the day](assets/tour.gif)

## The short version

- **Silence is a poor alarm.** At 15:00, calling the three people who have been quiet longest finds 47% of the days that end short. Calling the three with the smallest share of target done finds 58%.
- That is 11 points more, with a likely range of 10 to 13. Picking at random finds 38%.
- **Early on, use the past.** At 11:00 the best sign is how often someone fell short before (59%). In one of the two cities, share of target is no better than silence that early.
- So the desk calls anyone who is blocked first, then goes by past record at 11:00 and by share of target from 13:00.

![Share of short days found by each rule](assets/checks.png)

| Three calls to each team of eight | 11:00 | 13:00 | 15:00 | 17:00 |
|---|---:|---:|---:|---:|
| Smallest share of target done | 52% | 56% | 58% | 66% |
| Most left, minus their usual pace | 55% | 59% | 60% | 66% |
| Fell short most often before | 59% | 59% | 59% | 62% |
| Quiet for the longest | 47% | 43% | 47% | 50% |

"Most left, minus usual pace" is slightly ahead at 15:00. I still chose share of target, because it needs one column and no history, and the gap is about two points.

## What you do on the page

1. **Look.** Eight cameras stand on a table, one for each person. Each screen shows how much of the target is done and when news last came in.
2. **Choose.** It is 3 pm and you have three calls. Tap three cameras.
3. **Find out.** The sun goes down, the day finishes, and red screens show who missed the target.
4. **Learn the habit.** Two sets of 100 memory cards show how many missed days each way of choosing catches.
5. **Send the report.** A phone shows the closing message for the manager.

The four days in the game are real courier days. The names are made up. The cameras, table and light are drawn live in the browser with no 3D library, photo or downloaded model. When the view is still, the page averages up to 72 slightly different pictures into one, which gives the soft shadows and lens blur.

## The desk

The work is modelled on a team that sends field officers to businesses to film real tasks for training robots. It covers the whole day:

| When | Command | What you get |
|---|---|---|
| Morning | `rigroom plan` | Hours planned against target, people who need a backup business, footage that would break the variety limits, and how many backups and rigs you need |
| Every two hours | `rigroom check --at 15` | Who to call now, in order, with a message ready for WhatsApp |
| Evening | `rigroom close` | Usable hours, every lost hour with its reason, kit still out and kit to repair |

[reports/day_sheet.xlsx](reports/day_sheet.xlsx) does the checks and the closing report with live formulas, for a team that works in a spreadsheet.

The sample day gives this closing message:

```
Day closed: 37.5 usable hours of 48 planned (78%).
Hours lost: business said no 4, rig or card fault 2, travel or late start 1.5, failed quality check 1.5, over the variety limit 1.
0.5 hours have no reason yet.
Kit: 21 of 24 items back. Still out: Rig 04 (Dev), Card 08 (Dev), Card 15 (Hari).
To repair: Rig 07 (strap torn), Card 16 (will not read), Rig 11 (lens scratched).
```

**The sample day is made up**, including the names, places and limits. To run your own day, copy `data/sample_day`, change the six CSV files and add `--day your_folder`.

## Run it

```
pip install -e ".[dev]"
rigroom plan
rigroom check --at 11
rigroom close
rigroom study      # compare the calling rules again
rigroom report     # rebuild the results, chart, workbook and page
pytest -q
```

The team size, number of calls, limits and backup settings are in [config.yml](config.yml).

## How the test works

1. Each row is one courier on one day: the target, and how many stops were done by 11:00, 13:00, 15:00, 17:00 and 19:00.
2. A day is short when less than 90% of the target is done by 19:00.
3. People in the same city on the same day are grouped in teams of eight, neighbours together.
4. At each check, every rule picks three people. I count how many of the short days it caught.
5. A person's past record uses earlier days only. A test fails if today's result can leak into it.
6. Anyone who has already reached 90% goes last under every rule, so silence is not blamed for people who finished early.
7. The likely range comes from redrawing whole dates 1,000 times.

## What this cannot tell you

- The records are **parcel couriers in Chongqing and Yantai in 2022**. They stand in for field officers, whose day may run differently.
- The target counts every parcel accepted before 15:00. At 11:00 and 13:00 a real coordinator would not know the full number yet, so those two columns are a little kind to the rules that use it.
- Nobody was called in these records. The test shows who to call, **not how much a call helps**.
- The share of businesses that cancel (20%) is my assumption. Replace it with your own.
- One day in the game is small, so luck matters. On some days silence wins.

## Data

[LaDe-D](https://huggingface.co/datasets/Cainiao-AI/LaDe-D), last-mile delivery records from Cainiao, Apache 2.0. See [data/README.md](data/README.md) for what I kept and changed.

This is an independent student project, built with AI assistance. It is not connected with any company named here.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.
