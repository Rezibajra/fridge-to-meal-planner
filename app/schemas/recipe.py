from pydantic import BaseModel, Field
from typing import List, Optional
from app.schemas.ingredient import Ingredient
from datetime import datetime
from pydantic import ConfigDict

class RecipeRequest(BaseModel):
    dietary_preferences: List[str] = Field(default_factory=list)
    servings: int = Field(default=2, ge=1, le=10)
    max_prep_time_minutes: Optional[int] = Field(default=None, gt=0)

class RecipeIngredient(BaseModel):
    name: str
    quantity_value: Optional[float] = None
    quantity_unit: Optional[str] = None

class Recipe(BaseModel):
    recipe_name: str
    description: str
    prep_time_minutes: int
    servings: int
    ingredients_used: List[str]
    missing_ingredients: List[str]
    instructions: List[str]

    required_ingredients: List[RecipeIngredient] = Field(
        default_factory=list
    )
    insufficient_ingredients: List[str] = Field(default_factory=list)
    quantity_unknown_ingredients: List[str] = Field(default_factory=list)
    matching_score: float = Field(default=0, ge=0, le=100)

class RecipeRecommendations(BaseModel):
    recipes: List[Recipe]

class MealPlanResponse(BaseModel):
    detected_ingredients: List[Ingredient]
    recipes: List[Recipe]

class RecipeHistoryResponse(BaseModel):
    id: int
    recipe_name: str
    description: str
    prep_time_minutes: int
    servings: int
    ingredients_used: List[str]
    missing_ingredients: List[str]
    instructions: List[str]

    required_ingredients: List[RecipeIngredient]
    insufficient_ingredients: List[str]
    quantity_unknown_ingredients: List[str]

    matching_score: float
    is_favorite: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class FavoriteUpdate(BaseModel):
    is_favorite: bool