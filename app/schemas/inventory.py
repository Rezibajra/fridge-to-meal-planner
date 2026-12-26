from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


class IngredientCreate(BaseModel):

    name: str = Field(min_length=1, max_length=100)

    quantity: str = Field(min_length=1, max_length=100)

    condition: str = "Unknown"


class IngredientUpdate(BaseModel):

    name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    quantity: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    condition: Optional[str] = None


class IngredientResponse(BaseModel):

    id: int
    name: str
    quantity: str
    confidence: Optional[float]
    condition: str
    source: str

    model_config = ConfigDict(from_attributes=True)