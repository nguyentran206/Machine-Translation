from typing import Literal
from pydantic import BaseModel, Field, field_validator


class GenerationOptions(BaseModel):
    num_beams: int = Field(default=4, ge=1, le=8)
    max_new_tokens: int = Field(default=64, ge=1, le=64)


class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)
    model_id: str
    generation: GenerationOptions = Field(default_factory=GenerationOptions)

    @field_validator("text")
    @classmethod
    def non_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Text must not be blank")
        return value.strip()


class CompareRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)
    model_ids: list[str] = Field(min_length=1, max_length=3)
    generation: GenerationOptions = Field(default_factory=GenerationOptions)

    @field_validator("text")
    @classmethod
    def non_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Text must not be blank")
        return value.strip()


class FeedbackRequest(BaseModel):
    request_id: str
    model_id: str
    rating: Literal["positive", "negative"]
    comment: str | None = Field(default=None, max_length=500)
