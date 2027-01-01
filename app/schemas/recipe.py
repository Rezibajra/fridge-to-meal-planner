from pydantic import BaseModel, Field
from typing import List, Optional
from app.schemas.ingredient import Ingredient

class RecipeRequest(BaseModel):
    dietary_preferences: List[str] = Field(default_factory=list)
    servings: int = Field(default=2, ge=1, le=10)
    max_prep_time_minutes: Optional[int] = Field(default=None, gt=0)


class Recipe(BaseModel):
    recipe_name: str
    description: str
    prep_time_minutes: int
    servings: int
    ingredients_used: List[str]
    missing_ingredients: List[str]
    instructions: List[str]


class RecipeRecommendations(BaseModel):
    recipes: List[Recipe]

class MealPlanResponse(BaseModel):
    detected_ingredients: List[Ingredient]
    recipes: List[Recipe]