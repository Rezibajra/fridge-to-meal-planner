from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


class IngredientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    quantity: str = Field(min_length=1, max_length=100)
    quantity_value: Optional[float] = Field(default=None, gt=0)
    quantity_unit: Optional[str] = Field(default=None, max_length=30)
    condition: str = "Unknown"


class IngredientUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    quantity: Optional[str] = Field(default=None, min_length=1, max_length=100)
    quantity_value: Optional[float] = Field(default=None, gt=0)
    quantity_unit: Optional[str] = Field(default=None, max_length=30)
    condition: Optional[str] = None


class IngredientResponse(BaseModel):
    id: int
    name: str
    quantity: str
    quantity_value: Optional[float]
    quantity_unit: Optional[str]
    confidence: Optional[float]
    condition: str
    source: str

    model_config = ConfigDict(from_attributes=True)


class IngredientConsume(BaseModel):
    quantity_used: float = Field(gt=0)