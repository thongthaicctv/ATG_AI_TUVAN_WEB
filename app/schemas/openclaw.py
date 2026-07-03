from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.services.review_service import AI_TASK_STATUS_LABELS, REVIEW_STATUS_LABELS


class OpenClawArticleCreate(BaseModel):
    product_id: int = Field(..., ge=1)
    title: str
    slug: str | None = None
    summary: str | None = None
    content: str
    seo_title: str | None = None
    seo_description: str | None = None
    keywords: str | None = None
    status: str = "pending_review"

    @field_validator("title", "content")
    @classmethod
    def not_empty(cls, value: str) -> str:
        clean_value = value.strip()
        if not clean_value:
            raise ValueError("must not be empty")
        return clean_value

    @field_validator("status")
    @classmethod
    def valid_status(cls, value: str) -> str:
        if value not in REVIEW_STATUS_LABELS:
            raise ValueError("invalid review status")
        return value


class OpenClawArticleUpdate(BaseModel):
    title: str | None = None
    slug: str | None = None
    summary: str | None = None
    content: str | None = None
    seo_title: str | None = None
    seo_description: str | None = None
    keywords: str | None = None
    status: str | None = None

    @field_validator("title", "content")
    @classmethod
    def optional_not_empty(cls, value: str | None) -> str | None:
        if value is None:
            return value
        clean_value = value.strip()
        if not clean_value:
            raise ValueError("must not be empty")
        return clean_value

    @field_validator("status")
    @classmethod
    def optional_valid_status(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if value not in REVIEW_STATUS_LABELS:
            raise ValueError("invalid review status")
        return value


class OpenClawTaskReport(BaseModel):
    task_type: str
    status: str = "completed"
    message: str | None = None
    input_data: dict[str, Any] | list[Any] | str | None = None
    output_data: dict[str, Any] | list[Any] | str | None = None
    error_message: str | None = None

    @field_validator("task_type")
    @classmethod
    def task_type_not_empty(cls, value: str) -> str:
        clean_value = value.strip()
        if not clean_value:
            raise ValueError("task_type must not be empty")
        return clean_value

    @field_validator("status")
    @classmethod
    def valid_task_status(cls, value: str) -> str:
        if value not in AI_TASK_STATUS_LABELS:
            raise ValueError("invalid task status")
        return value
