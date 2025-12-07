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
    WeatherCondition,
    WeatherDescription,
    DailyWeather,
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


def get_or_create_location_for_point(session, lat: float, lon: float, elev: float | None):
    crs = get_or_create_crs(session, "EPSG:4326")
    location = (
        session.query(Location)
        .filter_by(latitude=lat, longitude=lon, elevation=elev, crs_id=crs.id)
        .one_or_none()
    )
    if location is None:
        location = Location(
            latitude=lat,
            longitude=lon,
            elevation=elev,
            crs_id=crs.id,
        )
        session.add(location)
        session.flush()
    return location


def get_visualcrossing_source_id(session) -> int:
    src = session.query(DataSource).filter_by(name="Visual Crossing").one_or_none()
    if src is None:
        src = DataSource(
            name="Visual Crossing",
            description=(
                "Weather API providing historical and forecast weather data, "
                "focused on easy-to-use and low-cost access."
            ),
            url="https://www.visualcrossing.com/",
            daily_request_limit=1000,
        )
        session.add(src)
        session.flush()
    return src.id


def get_or_create_condition(session, value: str | None) -> WeatherCondition | None:
    if not value:
        return None
    obj = session.query(WeatherCondition).filter_by(value=value).one_or_none()
    if obj is None:
        obj = WeatherCondition(value=value)
        session.add(obj)
        session.flush()
    return obj


def get_or_create_description(session, value: str | None) -> WeatherDescription | None:
    if not value:
        return None
    obj = session.query(WeatherDescription).filter_by(value=value).one_or_none()
    if obj is None:
        obj = WeatherDescription(value=value)
        session.add(obj)
        session.flush()
    return obj


def get_or_create_station_for_visualcrossing(
    session,
    source_id: int,
    station_id_str: str,
    station_meta: dict,
    default_timezone: str,
) -> MeteoStation:
    existing = (
        session.query(MeteoStation)
        .filter_by(source_id=source_id, source_station_id=station_id_str)
        .one_or_none()
    )
    if existing:
        if not existing.timezone:
            existing.timezone = default_timezone
        return existing

    lat = float(station_meta["latitude"])
    lon = float(station_meta["longitude"])
    elev = None  # высоты нет — храним как NULL

    location = get_or_create_location_for_point(session, lat, lon, elev)

    station = MeteoStation(
        source_id=source_id,
        location_id=location.id,
        source_station_id=station_id_str,
        name=station_meta.get("name") or station_id_str,
        country=None,
        region=None,
        wmo=None,
        icao=None,
        timezone=default_timezone or "UTC",  # NOT NULL
    )
    session.add(station)
    session.flush()
    return station


# ---------- parser one raw file ----------

def parse_visualcrossing_raw_file(path: str | Path):
    path = Path(path)
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    with SessionLocal() as session:
        source_id = get_visualcrossing_source_id(session)

        file_timezone = data.get("timezone") or "UTC"
        lat = float(data["latitude"])
        lon = float(data["longitude"])
        elev = None
        location = get_or_create_location_for_point(session, lat, lon, elev)

        raw_path_str = str(path.resolve())
        stations_meta: dict = data.get("stations", {})

        # ==== дневные данные ====
        for day in data.get("days", []):
            day_date = date.fromisoformat(day["datetime"])

            cond_obj = get_or_create_condition(session, day.get("conditions"))
            desc_obj = get_or_create_description(session, day.get("description"))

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

            daily.tempmax = day.get("tempmax")
            daily.tempmin = day.get("tempmin")
            daily.temp_avr = day.get("temp")

            daily.windspeed = day.get("windspeed")
            daily.windgust = day.get("windgust")
            daily.winddir = day.get("winddir")

            daily.pressure = day.get("pressure")

            daily.dew = day.get("dew")
            daily.humidity = day.get("humidity")
            daily.precip = day.get("precip")
            daily.precipprob = day.get("precipprob")
            daily.precipcover = day.get("precipcover")
            daily.snow = day.get("snow")
            daily.snowdepth = day.get("snowdepth")
            daily.cloudcover = day.get("cloudcover")
            daily.visibility = day.get("visibility")
            daily.solarradiation = day.get("solarradiation")
            daily.solarenergy = day.get("solarenergy")
            daily.uvindex = day.get("uvindex")
            daily.sunrise = day.get("sunrise")
            daily.sunset = day.get("sunset")
            daily.sunriseEpoch = day.get("sunriseEpoch")
            daily.sunsetEpoch = day.get("sunsetEpoch")
            daily.moonphase = day.get("moonphase")

            daily.conditions_id = cond_obj.id if cond_obj else None
            daily.description_id = desc_obj.id if desc_obj else None
            daily.raw_json_filepath = raw_path_str

            # станции для дня
            day_stations = day.get("stations") or []
            for st_id in day_stations:
                meta = stations_meta.get(st_id)
                if not meta:
                    continue
                station = get_or_create_station_for_visualcrossing(
                    session, source_id, st_id, meta, file_timezone
                )
                existing_link = (
                    session.query(WeatherStation)
                    .filter_by(station_id=station.id, daily_id=daily.id)
                    .one_or_none()
                )
                if existing_link is None:
                    ws = WeatherStation(
                        station_id=station.id,
                        daily_id=daily.id,
                        hourly_id=None,
                    )
                    session.add(ws)

            # ==== почасовые данные ====
            for hour in day.get("hours", []):
                hour_stations = hour.get("stations")
                # пропускаем часы без станций
                if not hour_stations:
                    continue

                dt = datetime.fromtimestamp(hour["datetimeEpoch"])

                cond_obj_h = get_or_create_condition(session, hour.get("conditions"))
                desc_obj_h = None  # у hourly нет description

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

                hourly.temp = hour.get("temp")
                hourly.temp_feels = hour.get("feelslike")
                hourly.windspeed = hour.get("windspeed")
                hourly.windgust = hour.get("windgust")
                hourly.winddir = hour.get("winddir")
                hourly.pressure = hour.get("pressure")
                hourly.dew = hour.get("dew")
                hourly.humidity = hour.get("humidity")
                hourly.precip = hour.get("precip")
                hourly.precipprob = hour.get("precipprob")
                hourly.snow = hour.get("snow")
                hourly.snowdepth = hour.get("snowdepth")
                hourly.cloudcover = hour.get("cloudcover")
                hourly.visibility = hour.get("visibility")
                hourly.solarradiation = hour.get("solarradiation")
                hourly.solarenergy = hour.get("solarenergy")
                hourly.uvindex = hour.get("uvindex")

                hourly.conditions_id = cond_obj_h.id if cond_obj_h else None
                hourly.description_id = desc_obj_h.id if desc_obj_h else None
                hourly.raw_json_filepath = raw_path_str

                # станции для этого часа
                for st_id in hour_stations:
                    meta = stations_meta.get(st_id)
                    if not meta:
                        continue
                    station = get_or_create_station_for_visualcrossing(
                        session, source_id, st_id, meta, file_timezone
                    )
                    existing_link = (
                        session.query(WeatherStation)
                        .filter_by(station_id=station.id, hourly_id=hourly.id)
                        .one_or_none()
                    )
                    if existing_link is None:
                        ws = WeatherStation(
                            station_id=station.id,
                            daily_id=None,
                            hourly_id=hourly.id,
                        )
                        session.add(ws)

        session.commit()
        print(f"Файл {path.name} обработан и данные вставлены.")


if __name__ == "__main__":
    for path in Path("../data/visual_crossing_data/raw").glob("*.json"):
        print(path)
        parse_visualcrossing_raw_file(path)
