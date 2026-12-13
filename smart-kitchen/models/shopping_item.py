from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from config import MAX_RESULTS
from models.common import blank_to_none


class AddShoppingItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_name: str = Field(min_length=1, max_length=100)
    quantity: float = Field(default=1, gt=0, le=100000)
    unit: str = Field(default="unit", min_length=1, max_length=20)
    note: Optional[str] = Field(default=None, max_length=200)

    @field_validator("product_name", "unit", mode="before")
    @classmethod
    def strip_text(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator("note", mode="before")
    @classmethod
    def empty_to_none(cls, v):
        return blank_to_none(v)


class CreateListIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[str] = Field(min_length=1, max_length=50)

    @field_validator("items")
    @classmethod
    def clean_items(cls, items):
        cleaned = [i.strip() for i in items]
        if any(not i or len(i) > 100 for i in cleaned):
            raise ValueError("every item must be a non-empty name of at most 100 characters")
        return cleaned


class ShoppingListIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    include_purchased: bool = False
    limit: int = Field(default=MAX_RESULTS, ge=1, le=200)


class ItemIdIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: int = Field(ge=1)
