from pydantic import BaseModel, ConfigDict, Field, field_validator

from config import MAX_INSTRUCTIONS_CHARS


class ImportRecipesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_recipes: int = Field(default=50, ge=1, le=200)


class OnlineSearchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ingredient: str = Field(min_length=1, max_length=100)
    limit: int = Field(default=5, ge=1, le=10)

    @field_validator("ingredient", mode="before")
    @classmethod
    def strip_text(cls, v):
        return v.strip() if isinstance(v, str) else v


class SuggestIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(default=5, ge=1, le=20)


class RecipeIdIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    recipe_id: int = Field(ge=1)


class RecipeDetailsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    recipe_id: int = Field(ge=1)
    max_chars: int = Field(default=MAX_INSTRUCTIONS_CHARS, ge=200, le=10000)


class AnalyzeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_meals: int = Field(default=3, ge=1, le=10)
