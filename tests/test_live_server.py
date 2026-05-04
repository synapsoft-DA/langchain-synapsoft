from __future__ import annotations

import os
from pathlib import Path

import pytest

from langchain_synapsoft import SynapDocuAnalyzerClient


@pytest.mark.live_server
def test_live_server_roundtrip() -> None:
    base_url = os.environ.get("SYNAP_DA_BASE_URL")
    api_key = os.environ.get("SYNAP_DA_API_KEY")
    sample_file = os.environ.get("SYNAP_SAMPLE_FILE")

    if not base_url or not api_key or not sample_file:
        pytest.skip("Set SYNAP_DA_BASE_URL, SYNAP_DA_API_KEY, and SYNAP_SAMPLE_FILE to run.")

    path = Path(sample_file)
    if not path.exists():
        pytest.skip(f"Sample file does not exist: {path}")

    client = SynapDocuAnalyzerClient(base_url=base_url, api_key=api_key)
    pages = client.process_file(path, timeout=300, poll_interval=2.0)

    assert pages
    assert pages[0].fid
    assert pages[0].content.strip()
