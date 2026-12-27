from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey, JSON

from app.database import Base


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String(10), primary_key=True)

    restaurant_id = Column(
        String(10),
        ForeignKey("restaurants.id"),
        nullable=False
    )

    name = Column(String(100), nullable=False)

    veg_type = Column(String(20), nullable=False)
    jain_friendly = Column(Boolean, default=False)

    spice_level = Column(Integer)
    allergens = Column(JSON, default=list)

    price = Column(Float, nullable=False)
    prep_minutes = Column(Integer)
    rating = Column(Float)