"""Input models (Pydantic) for inventory and expiration tools. They are the business validation layer:
the tool checks its parameters with a model before calling a service."""
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from config import EXPIRING_SOON_DAYS, MAX_RESULTS
from models.common import blank_to_none, check_iso_date

Location = Literal["fridge", "freezer", "pantry"]


class AddProductIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    quantity: float = Field(default=1, gt=0, le=100000)
    unit: str = Field(default="unit", min_length=1, max_length=20)
    category: Optional[str] = Field(default=None, max_length=50)
    expiration_date: Optional[str] = None
    location: Location = "fridge"

    @field_validator("name", "unit", mode="before")
    @classmethod
    def strip_text(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator("category", "expiration_date", mode="before")
    @classmethod
    def empty_to_none(cls, v):
        return blank_to_none(v)

    @field_validator("location", mode="before")
    @classmethod
    def lowercase(cls, v):
        return v.strip().lower() if isinstance(v, str) else v

    @field_validator("expiration_date")
    @classmethod
    def validate_date(cls, v):
        return check_iso_date(v)


class UpdateProductIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: int = Field(ge=1)
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    quantity: Optional[float] = Field(default=None, ge=0, le=100000)
    unit: Optional[str] = Field(default=None, min_length=1, max_length=20)
    category: Optional[str] = Field(default=None, max_length=50)
    expiration_date: Optional[str] = None
    location: Optional[Location] = None

    @field_validator("name", "unit", "category", "expiration_date", mode="before")
    @classmethod
    def empty_to_none(cls, v):
        return blank_to_none(v)

    @field_validator("location", mode="before")
    @classmethod
    def lowercase(cls, v):
        v = blank_to_none(v)
        return v.lower() if isinstance(v, str) else v

    @field_validator("expiration_date")
    @classmethod
    def validate_date(cls, v):
        return check_iso_date(v)

    @model_validator(mode="after")
    def require_one_field(self):
        fields = ("name", "quantity", "unit", "category", "expiration_date", "location")
        if all(getattr(self, f) is None for f in fields):
            raise ValueError("Provide at least one field to update "
                             "(name, quantity, unit, category, expiration_date or location)")
        return self


class ProductIdIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: int = Field(ge=1)


class LimitIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(default=MAX_RESULTS, ge=1, le=200)


class SearchProductIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=100)
    limit: int = Field(default=MAX_RESULTS, ge=1, le=200)

    @field_validator("query", mode="before")
    @classmethod
    def strip_text(cls, v):
        return v.strip() if isinstance(v, str) else v


class DaysLimitIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    days: int = Field(default=EXPIRING_SOON_DAYS, ge=1, le=365)
    limit: int = Field(default=MAX_RESULTS, ge=1, le=200)
