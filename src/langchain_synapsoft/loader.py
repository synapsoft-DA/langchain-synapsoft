"""LangChain loader for Synap DocuAnalyzer."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

from langchain_core.document_loaders.base import BaseLoader
from langchain_core.documents import Document

from .client import SynapDocuAnalyzerClient
from .types import LoaderMode, OutputType, PageResult, validate_loader_mode, validate_output_type


class SynapDocuAnalyzerLoader(BaseLoader):
    """Load Synap DocuAnalyzer output into LangChain documents."""

    def __init__(
        self,
        *,
        file_path: str | Path,
        base_url: str | None = None,
        api_key: str | None = None,
        output_type: OutputType | str = "md",
        mode: LoaderMode | str = "page",
        timeout: float = 300.0,
        poll_interval: float = 2.0,
        request_timeout: float = 30.0,
        verify_ssl: bool = True,
        page_delimiter: str = "\n\n---\n\n",
        client: SynapDocuAnalyzerClient | None = None,
    ) -> None:
        self.file_path = Path(file_path)
        self.base_url = base_url or os.environ.get("SYNAP_DA_BASE_URL")
        self.api_key = api_key or os.environ.get("SYNAP_DA_API_KEY")
        self.output_type: OutputType = validate_output_type(output_type)
        self.mode: LoaderMode = validate_loader_mode(mode)
        self.timeout = timeout
        self.poll_interval = poll_interval
        self.request_timeout = request_timeout
        self.verify_ssl = verify_ssl
        self.page_delimiter = page_delimiter
        self._client = client

        if self._client is None and (not self.base_url or not self.api_key):
            raise ValueError(
                "base_url and api_key are required unless a client instance is provided."
            )

    def _get_client(self) -> SynapDocuAnalyzerClient:
        if self._client is None:
            self._client = SynapDocuAnalyzerClient(
                base_url=self.base_url or "",
                api_key=self.api_key or "",
                request_timeout=self.request_timeout,
                verify_ssl=self.verify_ssl,
            )
        return self._client

    def _page_metadata(self, page: PageResult) -> dict[str, object]:
        return {
            "source": page.source or str(self.file_path),
            "fid": page.fid,
            "page_index": page.page_number - 1,
            "page_number": page.page_number,
            "total_pages": page.total_pages,
            "output_type": page.output_type,
            "converter": "synap_docuanalyzer",
            "base_url": self.base_url,
        }

    def _combine_pages(self, pages: list[PageResult]) -> Document:
        joined = self.page_delimiter.join(page.content for page in pages)
        first = pages[0]
        metadata = self._page_metadata(first)
        metadata["page_index"] = None
        metadata["page_number"] = None
        metadata["combined_pages"] = len(pages)
        return Document(page_content=joined, metadata=metadata)

    def lazy_load(self) -> Iterator[Document]:
        pages = self._get_client().process_file(
            self.file_path,
            output_type=self.output_type,
            timeout=self.timeout,
            poll_interval=self.poll_interval,
        )
        if self.mode == "single_document":
            yield self._combine_pages(pages)
            return

        for page in pages:
            yield Document(page_content=page.content, metadata=self._page_metadata(page))
