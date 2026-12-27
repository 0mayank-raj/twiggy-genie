from sqlalchemy import Column, Integer, String, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), unique=True)

    diet = Column(String(20), nullable=False)
    allergens = Column(JSON, default=list)

    city = Column(String(50), nullable=False)
    budget = Column(Integer, nullable=True)

    user = relationship("User", backref="profile")