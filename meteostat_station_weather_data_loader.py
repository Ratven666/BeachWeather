import os
import json
from datetime import datetime

import pandas as pd
from meteostat import Daily, Hourly

station_id = 'URKA0'

BASE_DIR = "data/data_meteostat_URKA0"
RAW_DAILY_DIR = os.path.join(BASE_DIR, "raw_daily")
RAW_HOURLY_DIR = os.path.join(BASE_DIR, "raw_hourly")
DAILY_DIR = os.path.join(BASE_DIR, "daily")
HOURLY_DIR = os.path.join(BASE_DIR, "hourly")

for d in [RAW_DAILY_DIR, RAW_HOURLY_DIR, DAILY_DIR, HOURLY_DIR]:
    os.makedirs(d, exist_ok=True)


def df_to_json_records(df: pd.DataFrame):
    if isinstance(df.index, pd.DatetimeIndex):
        df = df.copy()
        df.insert(0, "time", df.index.astype(str))
    return df.to_dict(orient="records")


start_year = 1988
end_year = 2024

for year in range(start_year, end_year + 1):
    date = datetime(year, 12, 6)
    day_start = datetime(year, 12, 6)
    day_end = datetime(year, 12, 6, 23, 59)

    # DAILY
    daily_df = Daily(station_id, day_start, day_start).fetch()
    if not daily_df.empty:
        # сырые daily в CSV
        raw_daily_path = os.path.join(RAW_DAILY_DIR, f"{station_id}_daily_{year}-12-06_raw.csv")
        daily_df.to_csv(raw_daily_path)

        # daily в JSON
        daily_records = df_to_json_records(daily_df)
        daily_json_path = os.path.join(DAILY_DIR, f"{station_id}_daily_{year}-12-06.json")
        with open(daily_json_path, "w", encoding="utf-8") as f:
            json.dump(daily_records, f, ensure_ascii=False, indent=4)

        print(f"[DAILY] {year}-12-06 OK")
    else:
        print(f"[DAILY] Нет данных для {year}-12-06")

    # HOURLY
    hourly_df = Hourly(station_id, day_start, day_end).fetch()
    if not hourly_df.empty:
        # сырые hourly в CSV
        raw_hourly_path = os.path.join(RAW_HOURLY_DIR, f"{station_id}_hourly_{year}-12-06_raw.csv")
        hourly_df.to_csv(raw_hourly_path)

        # hourly в JSON
        hourly_records = df_to_json_records(hourly_df)
        hourly_json_path = os.path.join(HOURLY_DIR, f"{station_id}_hourly_{year}-12-06.json")
        with open(hourly_json_path, "w", encoding="utf-8") as f:
            json.dump(hourly_records, f, ensure_ascii=False, indent=4)

        print(f"[HOURLY] {year}-12-06 OK")
    else:
        print(f"[HOURLY] Нет данных для {year}-12-06")

print("Готово.")
