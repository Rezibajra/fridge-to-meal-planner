from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func

from app.database import Base


class Ingredient(Base):

    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=False, index=True)

    quantity = Column(String(100), nullable=False)

    confidence = Column(Float, nullable=True)

    condition = Column(
        String(50),
        nullable=False,
        default="Unknown"
    )

    source = Column(
        String(20),
        nullable=False,
        default="manual"
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        onupdate=func.now()
    )