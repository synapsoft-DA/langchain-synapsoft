from __future__ import annotations

from langchain_synapsoft.types import PageResult


class StubClient:
    def __init__(self, pages: list[PageResult]) -> None:
        self.pages = pages

    def process_file(self, *args, **kwargs):  # noqa: ANN002, ANN003
        return list(self.pages)

    async def aprocess_file(self, *args, **kwargs):  # noqa: ANN002, ANN003
        return list(self.pages)


def sample_pages() -> list[PageResult]:
    return [
        PageResult(
            fid="fid-123",
            page_number=1,
            output_type="md",
            content="first page",
            total_pages=2,
            source="sample.docx",
        ),
        PageResult(
            fid="fid-123",
            page_number=2,
            output_type="md",
            content="second page",
            total_pages=2,
            source="sample.docx",
        ),
    ]
