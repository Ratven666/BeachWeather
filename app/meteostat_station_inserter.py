import json
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.creation_db import Base, DataSource, Location, MeteoStation, MeteostatStationInfo, CoordinateSystem


DB_URL = "sqlite:///weather.db"
engine = create_engine(DB_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

# Если нужно, создаём таблицы (один раз)
Base.metadata.create_all(engine)


def load_nearby_stations_json(path: str | Path):
    path = Path(path)
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)  # здесь массив станций


def get_meteostat_source_id(session):
    src = session.query(DataSource).filter_by(name="Meteostat").one_or_none()
    if src is None:
        raise RuntimeError("В data_sources нет записи с name='Meteostat'")
    return src.id


def get_or_create_location(session, lat: float, lon: float,
                           elev: float | None = None,
                           crs_code: str = "EPSG:4326"):
    """
    Ищет/создаёт Location с данными координатами.
    CRS — всегда EPSG:4326 (WGS84).
    """

    crs = session.query(CoordinateSystem).filter_by(code=crs_code).one_or_none()
    if crs is None:
        crs = CoordinateSystem(code=crs_code, description="WGS84 latitude/longitude")
        session.add(crs)
        session.flush()  # чтобы у crs появился id

    loc = (
        session.query(Location)
        .filter_by(latitude=lat, longitude=lon, elevation=elev, crs_id=crs.id)
        .one_or_none()
    )
    if loc is None:
        loc = Location(
            latitude=lat,
            longitude=lon,
            elevation=elev,
            crs_id=crs.id,
        )
        session.add(loc)
        session.flush()
    return loc


def parse_and_insert_meteostat_stations(json_path: str | Path):
    stations_data = load_nearby_stations_json(json_path)
    with SessionLocal() as session:
        source_id = get_meteostat_source_id(session)

        for item in stations_data:
            source_station_id = item["id"]          # напр. "37004" или "URKA0"
            name = item["name"]
            country = item.get("country")
            region = item.get("region")
            wmo = item.get("wmo")
            icao = item.get("icao")
            lat = float(item["latitude"])
            lon = float(item["longitude"])
            elev = float(item["elevation"]) if item["elevation"] is not None else None
            timezone = item["timezone"]

            hourly_start = item.get("hourly_start")
            hourly_end = item.get("hourly_end")
            daily_start = item.get("daily_start")
            daily_end = item.get("daily_end")
            monthly_start = item.get("monthly_start")
            monthly_end = item.get("monthly_end")

            # Проверяем, нет ли уже такой станции (по source_id + source_station_id)
            existing_station = (
                session.query(MeteoStation)
                .filter_by(source_id=source_id, source_station_id=source_station_id)
                .one_or_none()
            )
            if existing_station:
                # При желании можно обновлять поля
                existing_station.name = name
                existing_station.country = country
                existing_station.region = region
                existing_station.wmo = wmo
                existing_station.icao = icao
                existing_station.timezone = timezone

                # Обновляем meteostat_station_info (если есть)
                info = (
                    session.query(MeteostatStationInfo)
                    .filter_by(station_id=existing_station.id)
                    .one_or_none()
                )
                if info is None:
                    info = MeteostatStationInfo(
                        station_id=existing_station.id,
                        hourly_start=hourly_start,
                        hourly_end=hourly_end,
                        daily_start=daily_start,
                        daily_end=daily_end,
                        monthly_start=monthly_start,
                        monthly_end=monthly_end,
                    )
                    session.add(info)
                else:
                    info.hourly_start = hourly_start
                    info.hourly_end = hourly_end
                    info.daily_start = daily_start
                    info.daily_end = daily_end
                    info.monthly_start = monthly_start
                    info.monthly_end = monthly_end

                print(f"Обновлена станция Meteostat: {source_station_id} ({name})")
                continue

            # Создаём/находим Location
            location = get_or_create_location(session, lat, lon, elev)

            # Создаём MeteoStation
            station = MeteoStation(
                source_id=source_id,
                location_id=location.id,
                source_station_id=source_station_id,
                name=name,
                country=country,
                region=region,
                wmo=wmo,
                icao=icao,
                timezone=timezone,
            )
            session.add(station)
            session.flush()  # чтобы получить station.id

            # Создаём MeteostatStationInfo
            info = MeteostatStationInfo(
                station_id=station.id,
                hourly_start=hourly_start,
                hourly_end=hourly_end,
                daily_start=daily_start,
                daily_end=daily_end,
                monthly_start=monthly_start,
                monthly_end=monthly_end,
            )
            session.add(info)

            print(f"Добавлена станция Meteostat: {source_station_id} ({name})")

        session.commit()
        print("✅ Все станции из файла вставлены/обновлены.")


if __name__ == "__main__":
    parse_and_insert_meteostat_stations("../data/data_meteostat/nearby_stations_44.654471_37.849275.json")
