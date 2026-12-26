from pydantic import BaseModel, Field
from typing import List, Literal


class Ingredient(BaseModel):
    name: str = Field(
        description="Name of the detected ingredient"
    )

    quantity: str = Field(
        description="Estimated quantity of the ingredient"
    )

    confidence: float = Field(
        ge=0,
        le=1,
        description="Confidence score between 0 and 1"
    )

    condition: Literal[
        "Fresh",
        "Overripe",
        "Unclear",
        "Unknown"
    ]


class IngredientExtraction(BaseModel):
    ingredients: List[Ingredient]