from sqlalchemy import Column, Integer, String, ForeignKey, Float, DateTime
from sqlalchemy.sql import func

from app.database import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    status = Column(String(30), default="PLACED")

    total_amount = Column(Float, nullable=False)

    delivery_address = Column(String(255), nullable=False)
    eta_minutes = Column(Integer, nullable=False, default=30)
    distance_km = Column(Float, nullable=False, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())