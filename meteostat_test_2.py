# from meteostat import Stations, Point
#
# loc = Point(44.654471, 37.849275)
#
# stations = Stations()
# stations = stations.nearby(44.654471, 37.849275)  # передаём координаты явно
# stations_df = stations.fetch(25)
#
# print(stations_df)
# from tabulate import tabulate
# import pandas as pd
#
#
# print(tabulate(stations_df, headers='keys', tablefmt='psql'))

from meteostat import Stations, Point
from tabulate import tabulate
import pandas as pd
import json
import os

loc = Point(44.654471, 37.849275)

stations = Stations().nearby(44.654471, 37.849275)
stations_df = stations.fetch(25)

print(tabulate(stations_df, headers='keys', tablefmt='psql'))

# Папка для сохранения
os.makedirs("data/data_meteostat", exist_ok=True)
output_path = "data/data_meteostat/nearby_stations_44.654471_37.849275.json"

# 1) Переводим datetime и NaT в строки/None
def to_serializable(df: pd.DataFrame):
    df = df.reset_index()  # id -> обычная колонка
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].apply(lambda x: x.isoformat() if pd.notna(x) else None)
    return df

stations_serializable = to_serializable(stations_df)
records = stations_serializable.to_dict(orient="records")

# 2) Сохраняем в JSON
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=4)

print(f"Станции сохранены в {output_path}")