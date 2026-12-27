from sqlalchemy import Column, String, Float, Boolean, Integer

from app.database import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String(10), primary_key=True)

    name = Column(String(100), nullable=False)
    city = Column(String(50), nullable=False)
    cuisine = Column(String(50), nullable=False)

    description = Column(String, nullable=True)

    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)

    rating = Column(Float)
    open_hours = Column(String(50))
    is_open = Column(Boolean, default=True)

    price_band = Column(Integer)