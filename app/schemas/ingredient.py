from pydantic import BaseModel, Field
from typing import List, Literal, Optional


class Ingredient(BaseModel):
    name: str
    quantity: str

    quantity_value: Optional[float] = None
    quantity_unit: Optional[str] = None

    confidence: float = Field(ge=0, le=1)

    condition: Literal[
        "Fresh",
        "Overripe",
        "Unclear",
        "Unknown"
    ]


class IngredientExtraction(BaseModel):
    ingredients: List[Ingredient]