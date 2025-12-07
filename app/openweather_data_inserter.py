import json
from pathlib import Path
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.creation_db import (
    Base,
    CoordinateSystem,
    Location,
    DataSource,
    MeteoStation,
    WeatherCondition,
    WeatherDescription,
    HourlyWeather,
    WeatherStation,
)

DB_URL = "sqlite:///weather.db"
engine = create_engine(DB_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

Base.metadata.create_all(engine)


# ---------- helpers ----------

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


def get_openweather_source_id(session) -> int:
    src = session.query(DataSource).filter_by(name="OpenWeatherMap").one_or_none()
    if src is None:
        src = DataSource(
            name="OpenWeatherMap",
            description="Current weather and forecast from OpenWeather.",
            url="https://openweathermap.org/",
            daily_request_limit=1000,
        )
        session.add(src)
        session.flush()
    return src.id


def get_or_create_condition(session, text: str | None) -> WeatherCondition | None:
    if not text:
        return None
    obj = session.query(WeatherCondition).filter_by(value=text).one_or_none()
    if obj is None:
        obj = WeatherCondition(value=text)
        session.add(obj)
        session.flush()
    return obj


def get_or_create_description(session, text: str | None) -> WeatherDescription | None:
    if not text:
        return None
    obj = session.query(WeatherDescription).filter_by(value=text).one_or_none()
    if obj is None:
        obj = WeatherDescription(value=text)
        session.add(obj)
        session.flush()
    return obj


def get_or_create_virtual_station_for_point(
    session,
    source_id: int,
    location: Location,
    timezone_str: str = "UTC",
) -> MeteoStation:
    """
    Виртуальная станция OpenWeather для данной точки (одна на location).
    """
    source_station_id = f"OWM_VIRTUAL_{location.id}"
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
        name=f"OpenWeather virtual @({location.latitude},{location.longitude})",
        country=None,
        region=None,
        wmo=None,
        icao=None,
        timezone=timezone_str or "UTC",
    )
    session.add(st)
    session.flush()
    return st


# ---------- loader ----------

def load_openweather_current_json(path: str | Path):
    path = Path(path)
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    meta = data["meta"]
    db_ready = data["db_ready"]

    lat = meta["latitude"]
    lon = meta["longitude"]
    dt_iso = db_ready["datetime_utc"]
    dt = datetime.fromisoformat(dt_iso)

    with SessionLocal() as session:
        source_id = get_openweather_source_id(session)
        location = get_or_create_location(session, lat, lon, elev=None)
        # у current timezone нам известен через смещение в raw, но для виртуальной станции достаточно фиксированного значения
        virtual_station = get_or_create_virtual_station_for_point(
            session, source_id, location, timezone_str="Europe/Moscow"
        )

        cond_obj = get_or_create_condition(session, db_ready.get("conditions_text"))
        desc_obj = get_or_create_description(session, db_ready.get("description_text"))

        # HourlyWeather: уникально по (source_id, location_id, datetime)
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

        hourly.temp = db_ready.get("temp")
        hourly.temp_feels = db_ready.get("temp_feels")
        hourly.windspeed = db_ready.get("windspeed")
        hourly.windgust = db_ready.get("windgust")
        hourly.winddir = db_ready.get("winddir")
        hourly.pressure = db_ready.get("pressure")
        hourly.dew = db_ready.get("dew")
        hourly.humidity = db_ready.get("humidity")
        hourly.precip = db_ready.get("precip")
        hourly.precipprob = db_ready.get("precipprob")
        hourly.snow = db_ready.get("snow")
        hourly.snowdepth = db_ready.get("snowdepth")
        hourly.cloudcover = db_ready.get("cloudcover")
        hourly.visibility = db_ready.get("visibility")
        hourly.solarradiation = db_ready.get("solarradiation")
        hourly.solarenergy = db_ready.get("solarenergy")
        hourly.uvindex = db_ready.get("uvindex")

        hourly.conditions_id = cond_obj.id if cond_obj else None
        hourly.description_id = desc_obj.id if desc_obj else None
        hourly.raw_json_filepath = str(path.resolve())

        # связь через WeatherStation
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
        print(f"Файл {path.name} загружен в БД.")


if __name__ == "__main__":
    load_openweather_current_json("../data/openweather/openweather_current_20251202_161117.json")
