from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import date

class IngredientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    quantity: str = Field(min_length=1, max_length=100)
    quantity_value: Optional[float] = Field(default=None, gt=0)
    quantity_unit: Optional[str] = Field(default=None, max_length=30)
    condition: str = "Unknown"
    low_stock_threshold: Optional[float] = Field(default=None, gt=0)
    expiry_date: Optional[date] = None

class IngredientUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    quantity: Optional[str] = Field(default=None, min_length=1, max_length=100)
    quantity_value: Optional[float] = Field(default=None, gt=0)
    quantity_unit: Optional[str] = Field(default=None, max_length=30)
    condition: Optional[str] = None
    low_stock_threshold: Optional[float] = Field(default=None, gt=0)
    expiry_date: Optional[date] = None

class IngredientResponse(BaseModel):
    id: int
    name: str
    quantity: str
    quantity_value: Optional[float]
    quantity_unit: Optional[str]
    confidence: Optional[float]
    condition: str
    source: str
    low_stock_threshold: Optional[float]
    expiry_date: Optional[date]
    model_config = ConfigDict(from_attributes=True)


class IngredientConsume(BaseModel):
    quantity_used: float = Field(gt=0)