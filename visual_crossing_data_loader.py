import requests
import json
import os
from time import sleep

from SECRET import VISUALCROSSING_API_KEY

lat, lon = 44.654471, 37.849275
start_year = 1988
end_year = 2024
api_key = VISUALCROSSING_API_KEY  # замените на свой ключ

# Создаём структуру папок
BASE_DIR = "data/visual_crossing_data"
RAW_DIR = os.path.join(BASE_DIR, "raw")
DAILY_DIR = os.path.join(BASE_DIR, "daily")
HOURLY_DIR = os.path.join(BASE_DIR, "hourly")

os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(DAILY_DIR, exist_ok=True)
os.makedirs(HOURLY_DIR, exist_ok=True)

def fetch_weather_for_date(year, month=12, day=6):
    date_str = f"{year}-{month:02d}-{day:02d}"
    url = (
        f"https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline/"
        f"{lat},{lon}/{date_str}?unitGroup=metric&key={api_key}&include=days,hours,current,stations,everything"
    )
    response = requests.get(url)
    if response.status_code == 200:
        return date_str, response.json()
    else:
        print(f"Ошибка {response.status_code} для даты {date_str}: {response.text}")
        return date_str, None

def save_json(data, filename):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

for year in range(start_year, end_year + 1):
    date_str, data = fetch_weather_for_date(year)
    if not data:
        print(f"Пропуск {date_str} из-за ошибки.")
        continue

    # 1) Сохраняем сырые данные
    raw_path = os.path.join(RAW_DIR, f"weather_{year}_raw.json")
    save_json(data, raw_path)

    # 2) Сводка по дню
    if 'days' in data and len(data['days']) > 0:
        day_summary = data['days'][0]
        daily_path = os.path.join(DAILY_DIR, f"weather_{year}_summary.json")
        save_json(day_summary, daily_path)
    else:
        print(f"Нет дневных данных для {date_str}")
        continue

    # 3) Почасовые данные
    hours = day_summary.get('hours', [])
    hourly_path = os.path.join(HOURLY_DIR, f"weather_{year}_hours.json")
    save_json(hours, hourly_path)

    print(f"{date_str}: raw, summary и hours сохранены.")
    sleep(1)  # задержка, чтобы не упереться в лимиты API

print("Готово.")
