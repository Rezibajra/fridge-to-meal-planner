from sqlalchemy import Column, Integer, String, Float, DateTime, Date
from sqlalchemy.sql import func
from app.database import Base


class Ingredient(Base):
    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)

    # Original quantity detected by AI or entered by user
    quantity = Column(String(100), nullable=False)

    # Structured quantity for inventory tracking
    quantity_value = Column(Float, nullable=True)
    quantity_unit = Column(String(30), nullable=True)

    confidence = Column(Float, nullable=True)
    condition = Column(String(50), nullable=False, default="Unknown")
    source = Column(String(20), nullable=False, default="manual")
    low_stock_threshold = Column(Float, nullable=True)
    expiry_date = Column(Date, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
