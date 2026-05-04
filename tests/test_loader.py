from __future__ import annotations

from pathlib import Path

import pytest

from langchain_synapsoft.loader import SynapDocuAnalyzerLoader

from .conftest import StubClient, sample_pages


def test_loader_returns_page_documents(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.docx"
    file_path.write_text("dummy", encoding="utf-8")

    loader = SynapDocuAnalyzerLoader(
        file_path=file_path,
        client=StubClient(sample_pages()),
        mode="page",
    )

    docs = loader.load()

    assert len(docs) == 2
    assert docs[0].metadata["page_index"] == 0
    assert docs[0].metadata["page_number"] == 1
    assert docs[1].page_content == "second page"


def test_loader_can_combine_pages_into_single_document(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.docx"
    file_path.write_text("dummy", encoding="utf-8")

    loader = SynapDocuAnalyzerLoader(
        file_path=file_path,
        client=StubClient(sample_pages()),
        mode="single_document",
        page_delimiter="\n==\n",
    )

    docs = loader.load()

    assert len(docs) == 1
    assert docs[0].metadata["combined_pages"] == 2
    assert "first page\n==\nsecond page" == docs[0].page_content


def test_loader_rejects_invalid_output_type_early(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.docx"
    file_path.write_text("dummy", encoding="utf-8")

    with pytest.raises(ValueError, match="output_type must be one of"):
        SynapDocuAnalyzerLoader(
            file_path=file_path,
            client=StubClient(sample_pages()),
            output_type="markdown",
        )


def test_loader_rejects_invalid_mode_early(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.docx"
    file_path.write_text("dummy", encoding="utf-8")

    with pytest.raises(ValueError, match="mode must be one of"):
        SynapDocuAnalyzerLoader(
            file_path=file_path,
            client=StubClient(sample_pages()),
            mode="pages",
        )
