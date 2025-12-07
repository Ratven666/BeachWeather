import json
from pathlib import Path
from datetime import datetime, date

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.creation_db import (
    Base,
    CoordinateSystem,
    Location,
    DataSource,
    MeteoStation,
    DailyWeather,
    HourlyWeather,
    WeatherStation,
)

DB_URL = "sqlite:///weather.db"
engine = create_engine(DB_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

Base.metadata.create_all(engine)


def get_or_create_crs(session, code="EPSG:4326"):
    crs = session.query(CoordinateSystem).filter_by(code=code).one_or_none()
    if crs is None:
        crs = CoordinateSystem(code=code, description="WGS84 latitude/longitude")
        session.add(crs)
        session.flush()
    return crs


def get_or_create_location(session, lat: float, lon: float, elev: float | None = None):
    crs = get_or_create_crs(session, "EPSG:4326")
    loc = (
        session.query(Location)
        .filter_by(latitude=lat, longitude=lon, elevation=elev, crs_id=crs.id)
        .one_or_none()
    )
    if loc is None:
        loc = Location(latitude=lat, longitude=lon, elevation=elev, crs_id=crs.id)
        session.add(loc)
        session.flush()
    return loc


def get_open_meteo_source_id(session) -> int:
    src = session.query(DataSource).filter_by(name="Open-Meteo").one_or_none()
    if src is None:
        src = DataSource(
            name="Open-Meteo",
            description="Open-source weather API and free historical weather data.",
            url="https://open-meteo.com/",
            daily_request_limit=None,
        )
        session.add(src)
        session.flush()
    return src.id


def get_or_create_virtual_station_for_point(
    session,
    source_id: int,
    location: Location,
    timezone: str = "UTC",
) -> MeteoStation:
    """
    Создаёт ОДНУ «виртуальную» станцию для пары (Open‑Meteo, Location).
    """
    source_station_id = f"VIRTUAL_{source_id}_{location.id}"
    st = (
        session.query(MeteoStation)
        .filter_by(source_id=source_id, source_station_id=source_station_id)
        .one_or_none()
    )
    if st:
        return st

    st = MeteoStation(
        source_id=source_id,
        location_id=location.id,
        source_station_id=source_station_id,
        name=f"Open-Meteo virtual station @({location.latitude},{location.longitude})",
        country=None,
        region=None,
        wmo=None,
        icao=None,
        timezone=timezone,
    )
    session.add(st)
    session.flush()
    return st


def parse_open_meteo_daily(path_daily: str | Path):
    path_daily = Path(path_daily)
    with path_daily.open("r", encoding="utf-8") as f:
        daily_data = json.load(f)

    with SessionLocal() as session:
        source_id = get_open_meteo_source_id(session)

        for item in daily_data:
            lat = float(item["latitude"])
            lon = float(item["longitude"])
            location = get_or_create_location(session, lat, lon, elev=None)

            # виртуальная станция для этой точки
            virtual_station = get_or_create_virtual_station_for_point(
                session, source_id, location, timezone="Europe/Moscow"
            )

            d = item["daily"]
            # в daily всё в массивах с длиной 1
            day_date = date.fromisoformat(d["time"][0])

            daily = (
                session.query(DailyWeather)
                .filter_by(source_id=source_id, location_id=location.id, date=day_date)
                .one_or_none()
            )
            if daily is None:
                daily = DailyWeather(
                    source_id=source_id,
                    location_id=location.id,
                    date=day_date,
                )
                session.add(daily)
                session.flush()

            daily.tempmax = d.get("temperature_2m_max", [None])[0]
            daily.tempmin = d.get("temperature_2m_min", [None])[0]
            daily.temp_avr = d.get("temperature_2m_mean", [None])[0]

            daily.windspeed = d.get("windspeed_10m_max", [None])[0]
            daily.windgust = d.get("windgusts_10m_max", [None])[0]
            daily.winddir = d.get("winddirection_10m_dominant", [None])[0]

            daily.pressure = None  # в daily Open‑Meteo нет среднего давления напрямую

            daily.dew = None
            daily.humidity = None
            daily.precip = d.get("precipitation_sum", [None])[0]
            daily.precipprob = None
            daily.precipcover = None
            daily.snow = d.get("snowfall_sum", [None])[0]
            daily.snowdepth = None
            daily.cloudcover = None
            daily.visibility = None
            daily.solarradiation = d.get("shortwave_radiation_sum", [None])[0]
            daily.solarenergy = None
            daily.uvindex = None

            daily.sunrise = d.get("sunrise", [None])[0]
            daily.sunset = d.get("sunset", [None])[0]
            daily.sunriseEpoch = None
            daily.sunsetEpoch = None
            daily.moonphase = None

            daily.raw_json_filepath = str(path_daily.resolve())

            # привязка к виртуальной станции
            existing_link = (
                session.query(WeatherStation)
                .filter_by(station_id=virtual_station.id, daily_id=daily.id)
                .one_or_none()
            )
            if existing_link is None:
                ws = WeatherStation(
                    station_id=virtual_station.id,
                    daily_id=daily.id,
                    hourly_id=None,
                )
                session.add(ws)

        session.commit()
        print(f"Дневной файл {path_daily.name} обработан.")


def parse_open_meteo_hourly(path_hourly: str | Path):
    path_hourly = Path(path_hourly)
    with path_hourly.open("r", encoding="utf-8") as f:
        hourly_data = json.load(f)

    with SessionLocal() as session:
        source_id = get_open_meteo_source_id(session)

        for item in hourly_data:
            lat = float(item["latitude"])
            lon = float(item["longitude"])
            location = get_or_create_location(session, lat, lon, elev=None)

            virtual_station = get_or_create_virtual_station_for_point(
                session, source_id, location, timezone="Europe/Moscow"
            )

            h = item["hourly"]
            times = h["time"]
            n = len(times)

            for i in range(n):
                dt = datetime.fromisoformat(times[i])

                hourly = (
                    session.query(HourlyWeather)
                    .filter_by(source_id=source_id, location_id=location.id, datetime=dt)
                    .one_or_none()
                )
                if hourly is None:
                    hourly = HourlyWeather(
                        source_id=source_id,
                        location_id=location.id,
                        datetime=dt,
                    )
                    session.add(hourly)
                    session.flush()

                def getv(name):
                    arr = h.get(name)
                    return arr[i] if arr is not None else None

                hourly.temp = getv("temperature_2m")
                hourly.temp_feels = getv("apparent_temperature")

                hourly.windspeed = getv("windspeed_10m")
                hourly.windgust = getv("windgusts_10m")
                hourly.winddir = getv("winddirection_10m")

                hourly.pressure = getv("pressure_msl")

                hourly.dew = getv("dewpoint_2m")
                hourly.humidity = getv("relativehumidity_2m")
                hourly.precip = getv("precipitation")
                hourly.precipprob = None
                hourly.snow = getv("snowfall")
                hourly.snowdepth = getv("snow_depth")
                hourly.cloudcover = getv("cloudcover")
                hourly.visibility = None
                hourly.solarradiation = getv("shortwave_radiation")
                hourly.solarenergy = None
                hourly.uvindex = None

                hourly.raw_json_filepath = str(path_hourly.resolve())

                existing_link = (
                    session.query(WeatherStation)
                    .filter_by(station_id=virtual_station.id, hourly_id=hourly.id)
                    .one_or_none()
                )
                if existing_link is None:
                    ws = WeatherStation(
                        station_id=virtual_station.id,
                        daily_id=None,
                        hourly_id=hourly.id,
                    )
                    session.add(ws)

        session.commit()
        print(f"Почасовой файл {path_hourly.name} обработан.")


if __name__ == "__main__":
    parse_open_meteo_daily("../data/open‑meteo/daily_data/daily_6dec_1988_2024.json")
    parse_open_meteo_hourly("../data/open‑meteo/hourly_data/hourly_6dec_1988_2024.json")
