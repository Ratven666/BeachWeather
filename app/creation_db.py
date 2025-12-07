from datetime import date, datetime
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Text,
    Float,
    Date,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()

class CoordinateSystem(Base):
    __tablename__ = "coordinate_systems"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String, nullable=False, unique=True)   # 'EPSG:4326'
    description = Column(Text)

    locations = relationship("Location", back_populates="crs")


class Location(Base):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    elevation = Column(Float, default=None)

    crs_id = Column(Integer, ForeignKey("coordinate_systems.id"), nullable=False)
    crs = relationship("CoordinateSystem", back_populates="locations")

    stations = relationship("MeteoStation", back_populates="location")
    daily_weather = relationship("DailyWeather", back_populates="location")
    hourly_weather = relationship("HourlyWeather", back_populates="location")


class DataSource(Base):
    __tablename__ = "data_sources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False, unique=True)
    description = Column(Text)
    url = Column(String)
    daily_request_limit = Column(Integer)

    stations = relationship("MeteoStation", back_populates="source")
    daily_weather = relationship("DailyWeather", back_populates="source")
    hourly_weather = relationship("HourlyWeather", back_populates="source")


class MeteoStation(Base):
    __tablename__ = "meteo_stations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_id = Column(Integer, ForeignKey("data_sources.id"), nullable=False)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    source_station_id = Column(String, nullable=False)  # ID станции в источнике
    name = Column(String, nullable=False)
    country = Column(String)
    region = Column(String)
    wmo = Column(String)
    icao = Column(String)
    timezone = Column(String, nullable=False)

    __table_args__ = (
        UniqueConstraint("source_id", "source_station_id", name="uq_meteo_stations_source_station"),
    )

    source = relationship("DataSource", back_populates="stations")
    location = relationship("Location", back_populates="stations")
    meteostat_info = relationship(
        "MeteostatStationInfo",
        back_populates="station",
        uselist=False
    )
    weather_links = relationship("WeatherStation", back_populates="station")


class MeteostatStationInfo(Base):
    __tablename__ = "meteostat_station_info"

    station_id = Column(
        Integer,
        ForeignKey("meteo_stations.id"),
        primary_key=True
    )
    hourly_start = Column(String)
    hourly_end = Column(String)
    daily_start = Column(String)
    daily_end = Column(String)
    monthly_start = Column(String)
    monthly_end = Column(String)

    station = relationship("MeteoStation", back_populates="meteostat_info")


class WeatherCondition(Base):
    __tablename__ = "weather_conditions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    value = Column(Text, nullable=False, unique=True)

    daily_weather = relationship("DailyWeather", back_populates="conditions")
    hourly_weather = relationship("HourlyWeather", back_populates="conditions")


class WeatherDescription(Base):
    __tablename__ = "weather_descriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    value = Column(Text, nullable=False, unique=True)

    daily_weather = relationship("DailyWeather", back_populates="description")
    hourly_weather = relationship("HourlyWeather", back_populates="description")


class DailyWeather(Base):
    __tablename__ = "daily_weather"

    id = Column(Integer, primary_key=True, autoincrement=True)

    source_id = Column(Integer, ForeignKey("data_sources.id"), nullable=False)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    date = Column(Date, nullable=False)

    # Температура
    tempmax = Column(Float)
    tempmin = Column(Float)
    temp_avr = Column(Float)

    # Ветер
    windspeed = Column(Float)
    windgust = Column(Float)
    winddir = Column(Float)

    # Давление
    pressure = Column(Float)

    # Остальное
    dew = Column(Float)
    humidity = Column(Float)
    precip = Column(Float)
    precipprob = Column(Float)
    precipcover = Column(Float)
    snow = Column(Float)
    snowdepth = Column(Float)
    cloudcover = Column(Float)
    visibility = Column(Float)
    solarradiation = Column(Float)
    solarenergy = Column(Float)
    uvindex = Column(Float)
    sunrise = Column(String)
    sunset = Column(String)
    sunriseEpoch = Column(Integer)
    sunsetEpoch = Column(Integer)
    moonphase = Column(Float)

    conditions_id = Column(Integer, ForeignKey("weather_conditions.id"))
    description_id = Column(Integer, ForeignKey("weather_descriptions.id"))

    raw_json_filepath = Column(String)

    __table_args__ = (
        UniqueConstraint("source_id", "location_id", "date", name="uq_daily_source_location_date"),
    )

    source = relationship("DataSource", back_populates="daily_weather")
    location = relationship("Location", back_populates="daily_weather")
    conditions = relationship("WeatherCondition", back_populates="daily_weather")
    description = relationship("WeatherDescription", back_populates="daily_weather")
    weather_station_links = relationship("WeatherStation", back_populates="daily_weather")


class HourlyWeather(Base):
    __tablename__ = "hourly_weather"

    id = Column(Integer, primary_key=True, autoincrement=True)

    source_id = Column(Integer, ForeignKey("data_sources.id"), nullable=False)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    datetime = Column(DateTime, nullable=False)

    # Температура
    temp = Column(Float)
    temp_feels = Column(Float)

    # Ветер
    windspeed = Column(Float)
    windgust = Column(Float)
    winddir = Column(Float)

    # Давление
    pressure = Column(Float)

    # Остальное
    dew = Column(Float)
    humidity = Column(Float)
    precip = Column(Float)
    precipprob = Column(Float)
    snow = Column(Float)
    snowdepth = Column(Float)
    cloudcover = Column(Float)
    visibility = Column(Float)
    solarradiation = Column(Float)
    solarenergy = Column(Float)
    uvindex = Column(Float)

    conditions_id = Column(Integer, ForeignKey("weather_conditions.id"))
    description_id = Column(Integer, ForeignKey("weather_descriptions.id"))

    raw_json_filepath = Column(String)

    __table_args__ = (
        UniqueConstraint("source_id", "location_id", "datetime", name="uq_hourly_source_location_datetime"),
    )

    source = relationship("DataSource", back_populates="hourly_weather")
    location = relationship("Location", back_populates="hourly_weather")
    conditions = relationship("WeatherCondition", back_populates="hourly_weather")
    description = relationship("WeatherDescription", back_populates="hourly_weather")
    weather_station_links = relationship("WeatherStation", back_populates="hourly_weather")


class WeatherStation(Base):
    __tablename__ = "weather_stations"

    id = Column(Integer, primary_key=True, autoincrement=True)

    station_id = Column(Integer, ForeignKey("meteo_stations.id"), nullable=False)
    daily_id = Column(Integer, ForeignKey("daily_weather.id"))
    hourly_id = Column(Integer, ForeignKey("hourly_weather.id"))

    __table_args__ = (
        CheckConstraint(
            "(daily_id IS NOT NULL AND hourly_id IS NULL) OR "
            "(daily_id IS NULL AND hourly_id IS NOT NULL)",
            name="ck_weather_stations_daily_or_hourly"
        ),
    )

    station = relationship("MeteoStation", back_populates="weather_links")
    daily_weather = relationship("DailyWeather", back_populates="weather_station_links")
    hourly_weather = relationship("HourlyWeather", back_populates="weather_station_links")


# ==== создание БД и таблиц ====

def init_db(db_url: str = "sqlite:///weather.db"):
    engine = create_engine(db_url, echo=False, future=True)
    Base.metadata.create_all(engine)

    # Пример сессии
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    return engine, Session

def main():
    engine, Session = init_db()
    with Session() as session:
        crs_4326 = CoordinateSystem(code="EPSG:4326", description="WGS84 latitude/longitude")
        session.add(crs_4326)
        session.commit()
    return engine, session

if __name__ == "__main__":
    engine, Session = main()
