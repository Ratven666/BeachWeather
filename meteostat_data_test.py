import os
import json
from datetime import datetime

import pandas as pd
from meteostat import Point, Daily, Hourly

lat, lon = 44.654471, 37.849275
location = Point(lat, lon)

start_year = 1988
end_year = 2024

BASE_DIR = "data/data_meteostat"
DAILY_DIR = os.path.join(BASE_DIR, "daily")
HOURLY_DIR = os.path.join(BASE_DIR, "hourly")
RAW_DAILY_DIR = os.path.join(BASE_DIR, "raw_daily")
RAW_HOURLY_DIR = os.path.join(BASE_DIR, "raw_hourly")

os.makedirs(DAILY_DIR, exist_ok=True)
os.makedirs(HOURLY_DIR, exist_ok=True)
os.makedirs(RAW_DAILY_DIR, exist_ok=True)
os.makedirs(RAW_HOURLY_DIR, exist_ok=True)


def df_to_json_records(df: pd.DataFrame):
    if isinstance(df.index, pd.DatetimeIndex):
        df = df.copy()
        df.insert(0, "time", df.index.astype(str))
    return df.to_dict(orient="records")


for year in range(start_year, end_year + 1):
    start = datetime(year, 12, 6)
    end = datetime(year, 12, 6, 23, 59)

    # DAILY
    daily = Daily(location, start, start)
    daily_df = daily.fetch()

    if not daily_df.empty:
        # «Сырые» daily в CSV
        raw_daily_path = os.path.join(RAW_DAILY_DIR, f"daily_{year}_12_06_raw.csv")
        daily_df.to_csv(raw_daily_path)

        # Daily в JSON (как раньше)
        daily_json_path = os.path.join(DAILY_DIR, f"daily_{year}_12_06.json")
        daily_records = df_to_json_records(daily_df)
        with open(daily_json_path, "w", encoding="utf-8") as f:
            json.dump(daily_records, f, ensure_ascii=False, indent=4)

        print(f"Daily OK: {year}")
    else:
        print(f"Нет суточных данных для {year}-12-06")

    # HOURLY
    hourly = Hourly(location, start, end)
    hourly_df = hourly.fetch()

    if not hourly_df.empty:
        # «Сырые» hourly в CSV
        raw_hourly_path = os.path.join(RAW_HOURLY_DIR, f"hourly_{year}_12_06_raw.csv")
        hourly_df.to_csv(raw_hourly_path)

        # Hourly в JSON
        hourly_json_path = os.path.join(HOURLY_DIR, f"hourly_{year}_12_06.json")
        hourly_records = df_to_json_records(hourly_df)
        with open(hourly_json_path, "w", encoding="utf-8") as f:
            json.dump(hourly_records, f, ensure_ascii=False, indent=4)

        print(f"Hourly OK: {year}")
    else:
        print(f"Нет почасовых данных для {year}-12-06")

print("Готово.")
