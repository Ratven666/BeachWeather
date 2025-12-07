import requests
import json
import os
import time

# Координаты точки
LATITUDE = 44.654471
LONGITUDE = 37.849275

START_YEAR = 1988
END_YEAR = 2024

# Создаём папки для сохранения
os.makedirs("data/open‑meteo/daily_data", exist_ok=True)
os.makedirs("data/open‑meteo/hourly_data", exist_ok=True)

# Список ДОПУСТИМЫХ дневных параметров (из документации Open-Meteo)
DAILY_PARAMS = [
    "weathercode",
    "temperature_2m_max", "temperature_2m_min", "temperature_2m_mean",
    "apparent_temperature_max", "apparent_temperature_min", "apparent_temperature_mean",
    "sunrise", "sunset",
    "daylight_duration", "sunshine_duration",
    "precipitation_sum", "rain_sum", "showers_sum", "snowfall_sum",
    "precipitation_hours",
    "windgusts_10m_max",
    "windspeed_10m_max",
    "winddirection_10m_dominant",
    "shortwave_radiation_sum",
    "et0_fao_evapotranspiration"
]

# Список ДОПУСТИМЫХ почасовых параметров (из документации Open-Meteo)
HOURLY_PARAMS = [
    "temperature_2m",
    "relativehumidity_2m",
    "dewpoint_2m",
    "apparent_temperature",
    "pressure_msl",
    "surface_pressure",
    "precipitation",
    "rain",
    "showers",
    "snowfall",
    "snow_depth",
    "weathercode",
    "cloudcover",
    "cloudcover_low",
    "cloudcover_mid",
    "cloudcover_high",
    "shortwave_radiation",
    "direct_radiation",
    "diffuse_radiation",
    "direct_normal_irradiance",
    "windspeed_10m",
    "winddirection_10m",
    "windgusts_10m"
]

BASE_URL = "https://archive-api.open-meteo.com/v1/archive"


def fetch_json(params: dict):
    """Обёртка для запроса с обработкой ошибок и логированием."""
    try:
        resp = requests.get(BASE_URL, params=params, timeout=20)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.HTTPError as e:
        print(f"HTTP error: {e}")
    except Exception as e:
        print(f"Request error: {e}")
    return None


print("🚀 Старт сбора данных Open-Meteo")
print(f"📍 Точка: {LATITUDE}, {LONGITUDE}")
print(f"📅 Период: {START_YEAR}-{END_YEAR}, дата: 6 декабря")

# ======== ДНЕВНЫЕ ДАННЫЕ =========
daily_results = []
print("\n📊 Сбор ДНЕВНЫХ данных...")

for year in range(START_YEAR, END_YEAR + 1):
    date = f"{year}-12-06"
    print(f"  ▶ {year} (daily)...", end=" ")

    params_daily = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": date,
        "end_date": date,
        "daily": ",".join(DAILY_PARAMS),
        "temperature_unit": "celsius",
        "windspeed_unit": "kmh",
        "precipitation_unit": "mm",
        "timezone": "auto"
    }

    data = fetch_json(params_daily)
    if data and "daily" in data and data["daily"].get("time"):
        daily_results.append({
            "year": year,
            "date": date,
            "latitude": LATITUDE,
            "longitude": LONGITUDE,
            "daily": data["daily"]
        })
        print("OK")
    else:
        print("нет данных / ошибка")

    time.sleep(0.1)

daily_path = os.path.join("data/open‑meteo/daily_data", "daily_6dec_1988_2024.json")
with open(daily_path, "w", encoding="utf-8") as f:
    json.dump(daily_results, f, ensure_ascii=False, indent=2)

print(f"\n💾 Дневные данные сохранены в: {daily_path}")
print(f"  Кол-во лет с данными: {len(daily_results)}")

# ======== ПОЧАСОВЫЕ ДАННЫЕ =========
hourly_results = []
print("\n⏰ Сбор ПОЧАСОВЫХ данных...")

for year in range(START_YEAR, END_YEAR + 1):
    date = f"{year}-12-06"
    print(f"  ▶ {year} (hourly)...", end=" ")

    params_hourly = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": date,
        "end_date": date,
        "hourly": ",".join(HOURLY_PARAMS),
        "temperature_unit": "celsius",
        "windspeed_unit": "kmh",
        "precipitation_unit": "mm",
        "timezone": "auto"
    }

    data = fetch_json(params_hourly)
    if data and "hourly" in data and data["hourly"].get("time"):
        hourly_results.append({
            "year": year,
            "date": date,
            "latitude": LATITUDE,
            "longitude": LONGITUDE,
            "hourly": data["hourly"]
        })
        print("OK")
    else:
        print("нет данных / ошибка")

    time.sleep(0.1)

hourly_path = os.path.join("data/open‑meteo/hourly_data", "hourly_6dec_1988_2024.json")
with open(hourly_path, "w", encoding="utf-8") as f:
    json.dump(hourly_results, f, ensure_ascii=False, indent=2)

print(f"\n💾 Почасовые данные сохранены в: {hourly_path}")
print(f"  Кол-во лет с данными: {len(hourly_results)}")

print("\n✅ Готово!")
