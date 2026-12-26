# Data

## shifts.csv.gz (real)

18,109 courier days in Chongqing and Yantai in 2022, cut down from [LaDe-D](https://huggingface.co/datasets/Cainiao-AI/LaDe-D) by Cainiao (Apache 2.0).

| Column | Meaning |
|---|---|
| `city`, `date` | Where and when |
| `officer`, `area` | New numbers that replace the original courier and region numbers |
| `target` | Parcels the courier accepted before 15:00 that day |
| `done_11` to `done_19` | How many of those were delivered by that hour |
| `last_11` to `last_17` | Minute of the day of the latest delivery before that hour, empty if none |

Changes from the original: one row per courier and day, days with fewer than 20 parcels left out, and no locations or parcel numbers kept. The study uses 16,784 of the days, because couriers left over after making teams of eight are dropped.

To rebuild the file, download `delivery_cq` and `delivery_yt` from the page above and run:

```
pip install -e ".[prepare]"
rigroom prepare Chongqing=path/to/delivery_cq.parquet Yantai=path/to/delivery_yt.parquet
```

## sample_day (made up)

Six small files for one invented day with eight invented officers: `officers`, `jobs`, `updates`, `recordings`, `losses` and `kit`. Copy the folder to run a day of your own.
