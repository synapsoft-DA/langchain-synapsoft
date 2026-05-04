from __future__ import annotations

import pytest

from langchain_synapsoft.tool import SynapDocuAnalyzerTool

from .conftest import StubClient, sample_pages


def test_tool_invoke_returns_joined_content() -> None:
    tool = SynapDocuAnalyzerTool(client=StubClient(sample_pages()))

    content = tool.invoke({"file_path": "sample.docx", "mode": "single_document"})

    assert "first page" in content
    assert "second page" in content


@pytest.mark.asyncio
async def test_tool_ainvoke_supports_page_mode() -> None:
    tool = SynapDocuAnalyzerTool(client=StubClient(sample_pages()))

    content = await tool.ainvoke({"file_path": "sample.docx", "mode": "page"})

    assert "[Page 1]" in content
    assert "[Page 2]" in content
