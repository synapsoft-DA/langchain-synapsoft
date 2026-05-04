"""LangChain tool for Synap DocuAnalyzer."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from langchain_core.callbacks import AsyncCallbackManagerForToolRun, CallbackManagerForToolRun
from langchain_core.tools import BaseTool
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

from .client import SynapDocuAnalyzerClient
from .types import LoaderMode, OutputType, PageResult


class SynapDocuAnalyzerToolInput(BaseModel):
    """Arguments accepted by :class:`SynapDocuAnalyzerTool`."""

    file_path: str = Field(description="Local file path to upload to Synap DocuAnalyzer.")
    output_type: OutputType = Field(
        default="md",
        description="Output format to fetch from the Synap server.",
    )
    mode: LoaderMode = Field(
        default="single_document",
        description="Return one joined string or keep page-style separation.",
    )
    poll_interval: float = Field(default=2.0, ge=0.1)
    timeout: float = Field(default=300.0, ge=1.0)
    page_delimiter: str = Field(default="\n\n---\n\n")


class SynapDocuAnalyzerTool(BaseTool):
    """Expose Synap DocuAnalyzer as a LangChain tool."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str = "synap_docuanalyzer"
    description: str = (
        "Convert a local document with Synap DocuAnalyzer and return structured text. "
        "Use this when an agent needs markdown, JSON, XML, or LaTeX extracted from a file."
    )
    args_schema: type[BaseModel] = SynapDocuAnalyzerToolInput
    base_url: str | None = Field(default=None)
    api_key: str | None = Field(default=None, exclude=True, repr=False)
    default_output_type: OutputType = "md"
    default_mode: LoaderMode = "single_document"
    default_poll_interval: float = 2.0
    default_timeout: float = 300.0
    request_timeout: float = 30.0
    verify_ssl: bool = True
    _client: SynapDocuAnalyzerClient | None = PrivateAttr(default=None)

    def __init__(self, **data: Any) -> None:
        client = data.pop("client", None)
        super().__init__(**data)
        self._client = client

    def _get_client(self) -> SynapDocuAnalyzerClient:
        if self._client is None:
            resolved_base_url = self.base_url or os.environ.get("SYNAP_DA_BASE_URL")
            resolved_api_key = self.api_key or os.environ.get("SYNAP_DA_API_KEY")
            if not resolved_base_url or not resolved_api_key:
                raise ValueError(
                    "base_url and api_key are required unless a client instance is provided."
                )
            self._client = SynapDocuAnalyzerClient(
                base_url=resolved_base_url,
                api_key=resolved_api_key,
                request_timeout=self.request_timeout,
                verify_ssl=self.verify_ssl,
            )
        return self._client

    def _render_pages(
        self,
        pages: list[PageResult],
        *,
        mode: LoaderMode,
        page_delimiter: str,
    ) -> str:
        if mode == "single_document":
            return page_delimiter.join(page.content for page in pages)

        rendered_pages: list[str] = []
        for page in pages:
            rendered_pages.append(f"[Page {page.page_number}]\n{page.content}")
        return page_delimiter.join(rendered_pages)

    def _run(
        self,
        file_path: str,
        output_type: OutputType | None = None,
        mode: LoaderMode | None = None,
        poll_interval: float | None = None,
        timeout: float | None = None,
        page_delimiter: str = "\n\n---\n\n",
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        del run_manager
        pages = self._get_client().process_file(
            Path(file_path),
            output_type=output_type or self.default_output_type,
            timeout=timeout or self.default_timeout,
            poll_interval=poll_interval or self.default_poll_interval,
        )
        return self._render_pages(
            pages,
            mode=mode or self.default_mode,
            page_delimiter=page_delimiter,
        )

    async def _arun(
        self,
        file_path: str,
        output_type: OutputType | None = None,
        mode: LoaderMode | None = None,
        poll_interval: float | None = None,
        timeout: float | None = None,
        page_delimiter: str = "\n\n---\n\n",
        run_manager: AsyncCallbackManagerForToolRun | None = None,
    ) -> str:
        del run_manager
        pages = await self._get_client().aprocess_file(
            Path(file_path),
            output_type=output_type or self.default_output_type,
            timeout=timeout or self.default_timeout,
            poll_interval=poll_interval or self.default_poll_interval,
        )
        return self._render_pages(
            pages,
            mode=mode or self.default_mode,
            page_delimiter=page_delimiter,
        )
