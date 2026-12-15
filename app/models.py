"""SQLAlchemy database table definitions."""
from datetime import datetime
from sqlalchemy import Column, DateTime, Float, Integer, String
from .database import Base


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    nitrogen = Column(Float, nullable=False)
    phosphorus = Column(Float, nullable=False)
    potassium = Column(Float, nullable=False)
    temperature = Column(Float, nullable=False)
    humidity = Column(Float, nullable=False)
    ph = Column(Float, nullable=False)
    rainfall = Column(Float, nullable=False)
    predicted_crop = Column(String(100), nullable=False)
    # Stored as UTC. Existing schema uses a timezone-naive timestamp;
    # the API consistently treats it as UTC for display.
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
