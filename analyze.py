import argparse
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import numpy as np

SCRIPT_DIR = Path(__file__).parent
CONFIG_PATH = SCRIPT_DIR / "config.json"

parser = argparse.ArgumentParser(description="Energy consumption analysis")
parser.add_argument("csv_file", metavar="CSV_FILE",
                    help="Path to CSV file with energy meter readings")
parser.add_argument("--from", dest="date_from", metavar="YYYY-MM-DD",
                    help="Start date for analysis (inclusive)")
parser.add_argument("--to", dest="date_to", metavar="YYYY-MM-DD",
                    help="End date for analysis (inclusive)")
parser.add_argument("--generate-config", action="store_true",
                    help="Generate config.json from data. Requires --from and --to "
                         "to specify the reference 'normal' period")
args = parser.parse_args()

CSV_PATH = Path(args.csv_file)

if args.generate_config and (not args.date_from or not args.date_to):
    parser.error("--generate-config requires both --from and --to for the reference period")


def load_hourly_data():
    df = pd.read_csv(CSV_PATH)
    df["last_changed"] = pd.to_datetime(df["last_changed"])
    df["state"] = pd.to_numeric(df["state"], errors="coerce")
    df = df.dropna(subset=["state"]).sort_values("last_changed").reset_index(drop=True)
    df["consumption"] = df["state"].diff()
    df = df.iloc[1:].copy()
    df = df[df["consumption"] >= 0].copy()
    df.set_index("last_changed", inplace=True)

    hourly = df["consumption"].resample("1h").sum()
    hourly = hourly[hourly > 0]
    hourly_df = hourly.reset_index()
    hourly_df.columns = ["datetime", "consumption"]
    hourly_df["date"] = hourly_df["datetime"].dt.date
    hourly_df["hour"] = hourly_df["datetime"].dt.hour
    return hourly_df


def generate_config(hourly_df, ref_start, ref_end):
    ref = hourly_df[(hourly_df["date"] >= ref_start) & (hourly_df["date"] <= ref_end)]

    daily = ref.groupby("date")["consumption"].sum()
    dm, ds = float(daily.mean()), float(daily.std())

    hourly_profile = ref.groupby("hour")["consumption"].agg(["mean", "std"])

    hourly_thresholds = {}
    for h in range(24):
        if h in hourly_profile.index:
            m = float(hourly_profile.loc[h, "mean"])
            s = float(hourly_profile.loc[h, "std"])
        else:
            m, s = 0.0, 0.0
        hourly_thresholds[str(h)] = {
            "mean": round(m, 3),
            "std": round(s, 3),
            "low": round(max(0, m - 2 * s), 3),
            "high": round(m + 2 * s, 3),
        }

    config = {
        "reference_period": {
            "start": str(ref_start),
            "end": str(ref_end),
        },
        "daily": {
            "mean": round(dm, 2),
            "std": round(ds, 2),
            "low": round(max(0, dm - 2 * ds), 2),
            "high": round(dm + 2 * ds, 2),
        },
        "hourly": hourly_thresholds,
    }

    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"config.json generated for reference period {ref_start} — {ref_end}")
    print(f"  Days in reference period: {len(daily)}")
    print(f"  Daily mean: {dm:.2f} kWh, std: {ds:.2f} kWh")
    print(f"  Daily thresholds: {config['daily']['low']:.2f} — {config['daily']['high']:.2f} kWh")
    return config


# --- Load data ---
hourly_df = load_hourly_data()

# --- Generate config mode ---
if args.generate_config:
    ref_start = date.fromisoformat(args.date_from)
    ref_end = date.fromisoformat(args.date_to)
    generate_config(hourly_df, ref_start, ref_end)
    sys.exit(0)

# --- Analysis mode: load config ---
if not CONFIG_PATH.exists():
    print("config.json not found. Run with --generate-config --from DATE --to DATE first.",
          file=sys.stderr)
    sys.exit(1)

with open(CONFIG_PATH) as f:
    config = json.load(f)

daily_low = config["daily"]["low"]
daily_high = config["daily"]["high"]

thresholds = {}
for h in range(24):
    key = str(h)
    if key in config["hourly"]:
        thresholds[h] = (config["hourly"][key]["low"], config["hourly"][key]["high"])
    else:
        thresholds[h] = (0, 1.0)

daily = hourly_df.groupby("date")["consumption"].sum().reset_index()
daily.columns = ["date", "daily_kwh"]

ref = config["reference_period"]
ref_start = pd.Timestamp(ref["start"]).date()
ref_end = pd.Timestamp(ref["end"]).date()
ref_daily = daily[(daily["date"] >= ref_start) & (daily["date"] <= ref_end)]

print("=" * 70)
print(f"АНАЛИЗ РЕФЕРЕНСНОГО ПЕРИОДА ({ref['start']} — {ref['end']})")
print("=" * 70)
print(f"\nОбщее потребление:                {ref_daily['daily_kwh'].sum():.2f} kWh")
print(f"Среднесуточное потребление:        {config['daily']['mean']:.2f} kWh")
print(f"Стд. отклонение (сутки):           {config['daily']['std']:.2f} kWh")
print(f"Пороги суточного потребления:      {daily_low:.2f} — {daily_high:.2f} kWh")

print("\nПочасовые пороги типичного потребления (из config.json):")
print(f"{'Час':>4} | {'Среднее kWh':>12} | {'Мин. kWh':>9} | {'Макс. kWh':>10}")
print("-" * 45)
for h in range(24):
    cfg = config["hourly"][str(h)]
    print(f"{h:4d} | {cfg['mean']:12.3f} | {cfg['low']:9.3f} | {cfg['high']:10.3f}")

# --- Filter by date range if specified ---
date_from = date.fromisoformat(args.date_from) if args.date_from else None
date_to = date.fromisoformat(args.date_to) if args.date_to else None

if date_from:
    hourly_df = hourly_df[hourly_df["date"] >= date_from]
    daily = daily[daily["date"] >= date_from]
if date_to:
    hourly_df = hourly_df[hourly_df["date"] <= date_to]
    daily = daily[daily["date"] <= date_to]

range_label = "ВСЕЙ ИСТОРИИ"
if date_from or date_to:
    f = str(date_from) if date_from else str(daily["date"].min())
    t = str(date_to) if date_to else str(daily["date"].max())
    range_label = f"{f} — {t}"

# --- Classify each hour ---
hourly_df["hour_low"] = hourly_df["hour"].map(lambda h: thresholds[h][0])
hourly_df["hour_high"] = hourly_df["hour"].map(lambda h: thresholds[h][1])
hourly_df["is_typical"] = (
    (hourly_df["consumption"] >= hourly_df["hour_low"])
    & (hourly_df["consumption"] <= hourly_df["hour_high"])
)

daily_analysis = hourly_df.groupby("date").agg(
    total_kwh=("consumption", "sum"),
    typical_hours=("is_typical", "sum"),
    atypical_hours=("is_typical", lambda x: (~x).sum()),
    total_hours=("is_typical", "count"),
).reset_index()

daily_analysis["day_typical"] = (
    (daily_analysis["total_kwh"] >= daily_low)
    & (daily_analysis["total_kwh"] <= daily_high)
)

print("\n" + "=" * 70)
print(f"АНАЛИЗ {range_label}: ТИПИЧНОЕ vs НЕТИПИЧНОЕ ПОВЕДЕНИЕ ПО ДНЯМ")
print("=" * 70)
print(f"\n{'Дата':>12} | {'kWh':>8} | {'Тип. часы':>10} | {'Нетип. часы':>12} | {'Всего часов':>12} | {'День тип?':>10}")
print("-" * 75)

for _, row in daily_analysis.iterrows():
    marker = "  ✓" if row["day_typical"] else "  ✗"
    print(
        f"{str(row['date']):>12} | {row['total_kwh']:8.2f} | "
        f"{int(row['typical_hours']):10d} | {int(row['atypical_hours']):12d} | "
        f"{int(row['total_hours']):12d} | {marker:>10}"
    )

total_days = len(daily_analysis)
typical_days = daily_analysis["day_typical"].sum()
atypical_days = total_days - typical_days

print(f"\n{'ИТОГО':>12} | {'':>8} | {int(daily_analysis['typical_hours'].sum()):10d} | "
      f"{int(daily_analysis['atypical_hours'].sum()):12d} | "
      f"{int(daily_analysis['total_hours'].sum()):12d} |")

print(f"\nВсего дней:      {total_days}")
print(f"Типичных дней:   {typical_days}")
print(f"Нетипичных дней: {atypical_days}")

atypical = daily_analysis[~daily_analysis["day_typical"]]
if len(atypical) > 0:
    print("\nДетали нетипичных дней (суточное потребление за пределами нормы):")
    for _, row in atypical.iterrows():
        direction = "↑ выше" if row["total_kwh"] > daily_high else "↓ ниже"
        print(f"  {row['date']}: {row['total_kwh']:.2f} kWh ({direction} нормы)")

# --- Atypical consumption breakdown by time of day ---
atypical_hours = hourly_df[~hourly_df["is_typical"]].copy()
atypical_hours["excess"] = atypical_hours["consumption"] - atypical_hours["hour_high"]
atypical_hours.loc[atypical_hours["excess"] < 0, "excess"] = 0

night = atypical_hours[(atypical_hours["hour"] >= 23) | (atypical_hours["hour"] <= 6)]
day = atypical_hours[(atypical_hours["hour"] >= 7) & (atypical_hours["hour"] <= 22)]

night_excess = night["excess"].sum()
day_excess = day["excess"].sum()
total_excess = night_excess + day_excess

print("\n" + "=" * 70)
print("СУММА НЕТИПИЧНОГО ПОТРЕБЛЕНИЯ (превышение над верхним порогом)")
print("=" * 70)
if total_excess > 0:
    print(f"\n  Ночь (23:00 — 06:59):   {night_excess:8.2f} kWh  ({night_excess / total_excess * 100:5.1f}%)")
    print(f"  День (07:00 — 22:59):   {day_excess:8.2f} kWh  ({day_excess / total_excess * 100:5.1f}%)")
    print(f"  {'':─<26}{'─' * 14}")
    print(f"  Итого:                  {total_excess:8.2f} kWh")
else:
    print("\n  Нетипичное потребление не обнаружено.")
