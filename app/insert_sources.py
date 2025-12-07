from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.creation_db import Base, DataSource

# импортируешь свою модель DataSource и Base из того файла, где они объявлены

DB_URL = "sqlite:///weather.db"  # или твой фактический URL

engine = create_engine(DB_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

# если таблицы ещё не созданы:
Base.metadata.create_all(engine)

def insert_all_data_sources(sources):
    with SessionLocal() as session:
        # Чтобы не дублировать записи, попробуем upsert-поведение «найти или создать»
        for src in sources:
            existing = session.query(DataSource).filter_by(name=src.name).one_or_none()
            if existing is None:
                session.add(src)
                print(f"Добавлен источник: {src.name}")
            else:
                # при желании можно обновлять поля
                existing.description = src.description
                existing.url = src.url
                existing.daily_request_limit = src.daily_request_limit
                print(f"Обновлён источник: {src.name}")

        session.commit()
        print("Готово: все источники заведены в data_sources")

if __name__ == "__main__":
    sources = [
        DataSource(
            name="Open-Meteo",
            description=(
                "Open-source weather API with free access for non-commercial use. "
                "Historical and forecast data, no API key required."
            ),
            url="https://open-meteo.com/",
            daily_request_limit=10_000,  # fair use, без жёсткого лимита [attached_file:1]
        ),
        DataSource(
            name="Visual Crossing",
            description=(
                "Weather API providing historical and forecast weather data, "
                "focused on easy-to-use and low-cost access."
            ),
            url="https://www.visualcrossing.com/",
            daily_request_limit=1000,  # подставь фактический лимит из своего тарифа [attached_file:2]
        ),
        DataSource(
            name="Meteostat",
            description=(
                "Open weather and climate data for thousands of stations worldwide."
            ),
            url="https://meteostat.net/",
            daily_request_limit=500,  # зависи от плана API, можно оставить NULL [attached_file:3]
        ),
        DataSource(
            name="OpenWeatherMap",
            description=(
                "Popular weather API with current, forecast and historical data."
            ),
            url="https://openweathermap.org/",
            daily_request_limit=1000,  # пример для бесплатного/малого тарифа [attached_file:4]
        ),
    ]

    insert_all_data_sources(sources)
