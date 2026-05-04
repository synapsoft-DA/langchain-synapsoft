from __future__ import annotations

from pathlib import Path

from langchain_synapsoft.cli import main
from langchain_synapsoft.types import MonitorResult, PageResult


class StubSmokeClient:
    def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
        self.args = args
        self.kwargs = kwargs

    def monitor(self) -> MonitorResult:
        return MonitorResult(version="v1.5.2602", work_queue=0)

    def process_file(self, file_path: Path, **kwargs) -> list[PageResult]:  # noqa: ANN003
        return [
            PageResult(
                fid="fid-123",
                page_number=1,
                output_type="md",
                content=f"preview for {file_path.name}",
                total_pages=1,
                source=str(file_path),
            )
        ]


def test_cli_smoke_command_runs(monkeypatch, tmp_path: Path, capsys) -> None:
    sample_file = tmp_path / "sample.pdf"
    sample_file.write_text("dummy", encoding="utf-8")

    monkeypatch.setattr("langchain_synapsoft.cli.SynapDocuAnalyzerClient", StubSmokeClient)

    exit_code = main(
        [
            "--base-url",
            "https://example.test",
            "--api-key",
            "secret",
            "--sample-file",
            str(sample_file),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Monitor OK" in captured.out
    assert "Received 1 page(s)" in captured.out
