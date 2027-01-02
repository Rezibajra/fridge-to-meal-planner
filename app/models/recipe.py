from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, JSON, Float
from sqlalchemy.sql import func

from app.database import Base


class RecipeHistory(Base):
    __tablename__ = "recipe_history"

    id = Column(Integer, primary_key=True, index=True)

    recipe_name = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)

    prep_time_minutes = Column(Integer, nullable=False)
    servings = Column(Integer, nullable=False)

    ingredients_used = Column(JSON, nullable=False)
    missing_ingredients = Column(JSON, nullable=False)
    instructions = Column(JSON, nullable=False)
    required_ingredients = Column(JSON, nullable=False, default=list)
    insufficient_ingredients = Column(JSON, nullable=False, default=list)
    quantity_unknown_ingredients = Column(JSON, nullable=False, default=list)
    matching_score = Column(Float, nullable=False, default=0)
    is_favorite = Column(Boolean, default=False, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )