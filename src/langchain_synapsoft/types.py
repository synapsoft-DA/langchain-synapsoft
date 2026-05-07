"""Shared types for the Synap DocuAnalyzer integration."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

OutputType = Literal["md", "json", "xml", "latex"]
LoaderMode = Literal["page", "single_document"]

_OUTPUT_TYPE_ADAPTER = TypeAdapter(OutputType)
_LOADER_MODE_ADAPTER = TypeAdapter(LoaderMode)


def validate_output_type(value: str) -> OutputType:
    try:
        return _OUTPUT_TYPE_ADAPTER.validate_python(value)
    except ValidationError as exc:
        raise ValueError("output_type must be one of: md, json, xml, latex.") from exc


def validate_loader_mode(value: str) -> LoaderMode:
    try:
        return _LOADER_MODE_ADAPTER.validate_python(value)
    except ValidationError as exc:
        raise ValueError("mode must be one of: page, single_document.") from exc


class MonitorResult(BaseModel):
    """Response payload for the monitor endpoint."""

    model_config = ConfigDict(extra="allow")

    expired: str | bool | None = None
    version: str | None = None
    work_active: int | None = None
    work_queue: int | None = None


class UploadResult(BaseModel):
    """Response payload for an upload request."""

    model_config = ConfigDict(extra="allow")

    fid: str
    is_cashed: bool | None = None
    total_pages: int | None = None


class StatusResult(BaseModel):
    """Response payload for a file status request."""

    model_config = ConfigDict(extra="allow")

    filestatus: str
    total_pages: int | None = None


class PageResult(BaseModel):
    """Normalized single-page result returned by the client."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    fid: str
    page_number: int = Field(ge=1)
    output_type: OutputType
    content: str
    total_pages: int | None = None
    source: str | None = None
    raw_payload: dict[str, Any] | list[Any] | None = None
