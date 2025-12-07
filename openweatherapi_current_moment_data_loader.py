import json
import os
from pathlib import Path
from datetime import datetime, timezone

import requests

from SECRET import OPEN_WEATHER_API_KEY

# ================== НАСТРОЙКИ ==================

SERVICE_NAME = "openweather"
API_KEY = OPEN_WEATHER_API_KEY
LAT = 44.654471
LON = 37.849275
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

# Папка сервиса
OUTPUT_DIR = Path(SERVICE_NAME)


# ================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==================

def ensure_output_dir():
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def fetch_current_weather() -> dict:
    params = {
        "lat": LAT,
        "lon": LON,
        "appid": API_KEY,
        "units": "metric",
        "lang": "eng",
    }
    resp = requests.get(BASE_URL, params=params, timeout=10)
    if resp.status_code != 200:
        print("Status:", resp.status_code)
        print("Body:", resp.text)
        resp.raise_for_status()
    return resp.json()


def map_to_db_like_structure(raw: dict) -> dict:
    dt_utc = datetime.fromtimestamp(raw["dt"], tz=timezone.utc)
    dt_iso_utc = dt_utc.isoformat()

    main = raw.get("main", {}) or {}
    wind = raw.get("wind", {}) or {}
    clouds = raw.get("clouds", {}) or {}
    weather_arr = raw.get("weather", []) or []
    visibility = raw.get("visibility", None)

    cond_texts = [w.get("description") for w in weather_arr if w.get("description")]
    cond_value = ", ".join(cond_texts) if cond_texts else None
    desc_value = "; ".join(cond_texts) if cond_texts else None

    return {
        "datetime_utc": dt_iso_utc,

        # Температура
        "temp": main.get("temp"),
        "temp_feels": main.get("feels_like"),

        # Ветер
        "windspeed": wind.get("speed"),
        "windgust": wind.get("gust"),
        "winddir": wind.get("deg"),

        # Давление
        "pressure": main.get("pressure"),

        # Остальное
        "dew": None,
        "humidity": main.get("humidity"),
        "precip": None,
        "precipprob": None,
        "snow": None,
        "snowdepth": None,
        "cloudcover": clouds.get("all"),
        "visibility": visibility,
        "solarradiation": None,
        "solarenergy": None,
        "uvindex": None,

        # Для нормализации в weather_conditions / weather_descriptions
        "conditions_text": cond_value,
        "description_text": desc_value,

        # Доп. сырьё
        "coord": raw.get("coord"),
        "sys": raw.get("sys"),
        "name": raw.get("name"),
        "weather_raw": weather_arr,
        "wind_raw": wind,
        "main_raw": main,
        "clouds_raw": clouds,
    }


def save_current_json():
    ensure_output_dir()

    print("Запрашиваем текущую погоду (weather 2.5)...")
    raw = fetch_current_weather()
    mapped = map_to_db_like_structure(raw)

    now_utc = datetime.now(timezone.utc)
    fname = f"{SERVICE_NAME}_current_{now_utc.strftime('%Y%m%d_%H%M%S')}.json"
    out_path = OUTPUT_DIR / fname

    out_obj = {
        "meta": {
            "service": SERVICE_NAME,
            "saved_at_utc": now_utc.isoformat(),
            "latitude": LAT,
            "longitude": LON,
        },
        "db_ready": mapped,
        "raw": raw,
    }

    with out_path.open("w", encoding="utf-8") as f:
        json.dump(out_obj, f, ensure_ascii=False, indent=2)

    print(f"Текущая погода сохранена в {out_path}")


if __name__ == "__main__":
    save_current_json()
