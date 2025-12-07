import json
from pathlib import Path
from datetime import datetime, date

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.creation_db import (
    Base,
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


def get_meteostat_source_id(session) -> int:
    src = session.query(DataSource).filter_by(name="Meteostat").one_or_none()
    if src is None:
        raise RuntimeError("В data_sources нет источника 'Meteostat'")
    return src.id


def get_station_by_code(session, source_id: int, station_code: str) -> MeteoStation:
    st = (
        session.query(MeteoStation)
        .filter_by(source_id=source_id, source_station_id=station_code)
        .one_or_none()
    )
    if st is None:
        raise RuntimeError(f"Станция Meteostat {station_code} не найдена")
    return st


# ---------- дневные данные Meteostat ----------

def parse_meteostat_daily(path: str | Path):
    path = Path(path)
    station_code = path.stem.split("_")[0]  # URKA0_daily_2010-12-06 -> URKA0

    with path.open("r", encoding="utf-8") as f:
        records = json.load(f)  # список объектов с полями time, tavg, ...

    with SessionLocal() as session:
        source_id = get_meteostat_source_id(session)
        station = get_station_by_code(session, source_id, station_code)
        location_id = station.location_id

        for row in records:
            d = date.fromisoformat(row["time"])

            daily = (
                session.query(DailyWeather)
                .filter_by(source_id=source_id, location_id=location_id, date=d)
                .one_or_none()
            )
            if daily is None:
                daily = DailyWeather(
                    source_id=source_id,
                    location_id=location_id,
                    date=d,
                )
                session.add(daily)
                session.flush()

            daily.temp_avr = row.get("tavg")
            daily.tempmin = row.get("tmin")
            daily.tempmax = row.get("tmax")

            daily.precip = row.get("prcp")
            daily.snow = row.get("snow")
            daily.windspeed = row.get("wspd")
            daily.windgust = row.get("wpgt")
            daily.winddir = row.get("wdir")
            daily.pressure = row.get("pres")
            daily.raw_json_filepath = str(path.resolve())

            existing_link = (
                session.query(WeatherStation)
                .filter_by(station_id=station.id, daily_id=daily.id)
                .one_or_none()
            )
            if existing_link is None:
                session.add(
                    WeatherStation(
                        station_id=station.id,
                        daily_id=daily.id,
                        hourly_id=None,
                    )
                )

        session.commit()
        print(f"Дневной файл {path.name} для станции {station_code} загружен.")


# ---------- почасовые данные Meteostat ----------

def parse_meteostat_hourly(path: str | Path):
    path = Path(path)
    station_code = path.stem.split("_")[0]  # URKA0_hourly_1988-12-06 -> URKA0

    with path.open("r", encoding="utf-8") as f:
        records = json.load(f)

    with SessionLocal() as session:
        source_id = get_meteostat_source_id(session)
        station = get_station_by_code(session, source_id, station_code)
        location_id = station.location_id

        for row in records:
            dt = datetime.fromisoformat(row["time"])

            hourly = (
                session.query(HourlyWeather)
                .filter_by(source_id=source_id, location_id=location_id, datetime=dt)
                .one_or_none()
            )
            if hourly is None:
                hourly = HourlyWeather(
                    source_id=source_id,
                    location_id=location_id,
                    datetime=dt,
                )
                session.add(hourly)
                session.flush()

            hourly.temp = row.get("temp")
            hourly.temp_feels = None
            hourly.dew = row.get("dwpt")
            hourly.humidity = row.get("rhum")
            hourly.precip = row.get("prcp")
            hourly.snow = row.get("snow")
            hourly.windspeed = row.get("wspd")
            hourly.windgust = row.get("wpgt")
            hourly.winddir = row.get("wdir")
            hourly.pressure = row.get("pres")
            hourly.raw_json_filepath = str(path.resolve())

            existing_link = (
                session.query(WeatherStation)
                .filter_by(station_id=station.id, hourly_id=hourly.id)
                .one_or_none()
            )
            if existing_link is None:
                session.add(
                    WeatherStation(
                        station_id=station.id,
                        daily_id=None,
                        hourly_id=hourly.id,
                    )
                )

        session.commit()
        print(f"Почасовой файл {path.name} для станции {station_code} загружен.")


if __name__ == "__main__":
    # пример обхода директорий
    daily_dir = Path("../data/data_meteostat_URKA0/daily")
    hourly_dir = Path("../data/data_meteostat_URKA0/hourly")

    for path in daily_dir.glob("*.json"):
        parse_meteostat_daily(path)

    for path in hourly_dir.glob("*.json"):
        parse_meteostat_hourly(path)
