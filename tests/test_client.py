from __future__ import annotations

from pathlib import Path

import httpx
import pytest
import respx

from langchain_synapsoft.client import SynapDocuAnalyzerClient
from langchain_synapsoft.exceptions import SynapApiError, SynapAuthenticationError


def test_process_file_uses_root_endpoints_and_fetches_all_pages(tmp_path: Path) -> None:
    sample_file = tmp_path / "sample.docx"
    sample_file.write_bytes(b"dummy")

    client = SynapDocuAnalyzerClient(base_url="https://example.test", api_key="secret")

    with respx.mock(assert_all_called=True) as router:
        router.post("https://example.test/monitor").respond(
            200, json={"status": 200, "result": {"version": "v1.5.2602"}}
        )
        router.post("https://example.test/da").respond(
            200, json={"status": 200, "result": {"fid": "fid-1"}}
        )
        router.post("https://example.test/filestatus/fid-1").mock(
            side_effect=[
                httpx.Response(200, json={"status": 200, "result": {"filestatus": "PROCESSING"}}),
                httpx.Response(
                    200,
                    json={"status": 200, "result": {"filestatus": "SUCCESS", "total_pages": 2}},
                ),
            ]
        )
        router.post("https://example.test/result/fid-1").mock(
            side_effect=[
                httpx.Response(200, text="page one"),
                httpx.Response(200, text="page two"),
            ]
        )

        pages = client.process_file(sample_file, timeout=5, poll_interval=0.01)

    assert [page.page_number for page in pages] == [1, 2]
    assert [page.content for page in pages] == ["page one", "page two"]


def test_client_falls_back_to_api_suffix(tmp_path: Path) -> None:
    sample_file = tmp_path / "sample.docx"
    sample_file.write_bytes(b"dummy")

    client = SynapDocuAnalyzerClient(base_url="https://example.test", api_key="secret")

    with respx.mock(assert_all_called=True) as router:
        router.post("https://example.test/monitor").respond(404)
        router.post("https://example.test/api/monitor").respond(
            200, json={"status": 200, "result": {"version": "legacy"}}
        )
        router.post("https://example.test/api/da").respond(
            200, json={"status": 200, "result": {"fid": "fid-1"}}
        )
        router.post("https://example.test/api/filestatus/fid-1").respond(
            200, json={"status": 200, "result": {"filestatus": "SUCCESS", "total_pages": 1}}
        )
        router.post("https://example.test/api/result/fid-1").respond(200, text="page one")

        pages = client.process_file(sample_file, timeout=5, poll_interval=0.01)

    assert len(pages) == 1
    assert pages[0].content == "page one"


def test_client_keeps_trying_suffixes_when_root_monitor_returns_405_html(tmp_path: Path) -> None:
    sample_file = tmp_path / "sample.docx"
    sample_file.write_bytes(b"dummy")

    client = SynapDocuAnalyzerClient(base_url="https://example.test", api_key="secret")

    with respx.mock(assert_all_called=True) as router:
        router.post("https://example.test/monitor").respond(
            405,
            text="<html><body>Method Not Allowed</body></html>",
            headers={"content-type": "text/html"},
        )
        router.post("https://example.test/api/monitor").respond(
            200, json={"status": 200, "result": {"version": "legacy"}}
        )
        router.post("https://example.test/api/da").respond(
            200, json={"status": 200, "result": {"fid": "fid-1"}}
        )
        router.post("https://example.test/api/filestatus/fid-1").respond(
            200, json={"status": 200, "result": {"filestatus": "SUCCESS", "total_pages": 1}}
        )
        router.post("https://example.test/api/result/fid-1").respond(200, text="page one")

        pages = client.process_file(sample_file, timeout=5, poll_interval=0.01)

    assert len(pages) == 1
    assert pages[0].content == "page one"


def test_monitor_raises_mapped_error_on_auth_failure() -> None:
    client = SynapDocuAnalyzerClient(base_url="https://example.test", api_key="bad-key")

    with respx.mock(assert_all_called=True) as router:
        router.post("https://example.test/monitor").respond(
            401, json={"status": 401, "result": "Authentication failed"}
        )

        try:
            client.monitor()
        except SynapAuthenticationError as exc:
            assert exc.status_code == 401
            assert exc.api_status == 401
        else:
            raise AssertionError("Expected SynapAuthenticationError to be raised")


def test_get_page_pretty_prints_json() -> None:
    client = SynapDocuAnalyzerClient(base_url="https://example.test", api_key="secret")

    with respx.mock(assert_all_called=True) as router:
        router.post("https://example.test/monitor").respond(
            200, json={"status": 200, "result": {"version": "v1.5.2602"}}
        )
        router.post("https://example.test/result/fid-1").respond(
            200, json={"title": "example", "items": [1, 2]}
        )

        page = client.get_page("fid-1", page_number=1, output_type="json")

    assert '"title": "example"' in page.content
    assert page.raw_payload == {"title": "example", "items": [1, 2]}


def test_get_page_raises_for_result_wrapper_failure() -> None:
    client = SynapDocuAnalyzerClient(base_url="https://example.test", api_key="secret")

    with respx.mock(assert_all_called=True) as router:
        router.post("https://example.test/monitor").respond(
            200, json={"status": 200, "result": {"version": "v1.5.2602"}}
        )
        router.post("https://example.test/result/fid-1").respond(
            200, json={"status": 404, "message": "Result not found"}
        )

        with pytest.raises(SynapApiError) as exc_info:
            client.get_page("fid-1", page_number=1)

    assert exc_info.value.status_code == 200
    assert exc_info.value.api_status == 404
