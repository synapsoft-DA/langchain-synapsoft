"""HTTP client for Synap DocuAnalyzer."""

from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path
from typing import Any

import httpx

from .exceptions import SynapApiError, SynapDocuAnalyzerError, build_api_error
from .types import MonitorResult, OutputType, PageResult, StatusResult, UploadResult


class SynapDocuAnalyzerClient:
    """Minimal client covering the verified Synap DocuAnalyzer REST flow."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        request_timeout: float = 30.0,
        verify_ssl: bool = True,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.request_timeout = request_timeout
        self.verify_ssl = verify_ssl
        self._api_suffix: str | None = "" if self.base_url.endswith("/api") else None
        self._client = httpx.Client(timeout=self.request_timeout, verify=self.verify_ssl)

    def close(self) -> None:
        """Close the underlying HTTP client."""

        self._client.close()

    async def aclose(self) -> None:
        """Async close helper."""

        await asyncio.to_thread(self.close)

    def __enter__(self) -> SynapDocuAnalyzerClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _candidate_suffixes(self) -> list[str]:
        if self._api_suffix is not None:
            return [self._api_suffix]
        return ["", "/api"]

    def _build_url(self, path: str, *, suffix: str | None = None) -> str:
        path = path if path.startswith("/") else f"/{path}"
        selected_suffix = self._api_suffix if suffix is None else suffix
        selected_suffix = selected_suffix or ""
        return f"{self.base_url}{selected_suffix}{path}"

    def _extract_message(self, payload: Any, fallback: str) -> str:
        if isinstance(payload, dict):
            if isinstance(payload.get("message"), str):
                return payload["message"]
            result = payload.get("result")
            if isinstance(result, str):
                return result
        return fallback

    def _load_json_payload(self, response: httpx.Response) -> Any:
        return response.json()

    def _get_api_status(self, payload: Any) -> int | None:
        if isinstance(payload, dict) and isinstance(payload.get("status"), int):
            return payload["status"]
        return None

    def _looks_like_api_wrapper(self, payload: Any) -> bool:
        return isinstance(payload, dict) and "status" in payload and (
            "message" in payload or "result" in payload
        )

    def _parse_api_wrapper(self, response: httpx.Response) -> dict[str, Any]:
        payload = self._load_json_payload(response)
        if not isinstance(payload, dict):
            raise SynapDocuAnalyzerError("Expected a JSON object response from Synap API.")
        api_status = self._get_api_status(payload)
        if response.status_code >= 400 or (api_status is not None and api_status != 200):
            message = self._extract_message(payload, response.text)
            raise build_api_error(
                message,
                status_code=response.status_code,
                api_status=api_status,
                payload=payload,
            )
        return payload

    def _discover_api_suffix(self) -> str:
        if self._api_suffix is not None:
            return self._api_suffix

        body = {"api_key": self.api_key}
        last_response: httpx.Response | None = None

        for suffix in self._candidate_suffixes():
            response = self._client.post(self._build_url("/monitor", suffix=suffix), json=body)
            last_response = response
            if response.status_code in {404, 405}:
                continue
            try:
                self._parse_api_wrapper(response)
            except json.JSONDecodeError:
                continue
            except SynapApiError as exc:
                if exc.status_code == 405 or exc.api_status in {404, 405}:
                    continue
                raise exc
            self._api_suffix = suffix
            return suffix

        if last_response is not None:
            raise build_api_error(
                "Unable to discover a working Synap API path.",
                status_code=last_response.status_code,
            )
        raise SynapDocuAnalyzerError("Unable to discover a working Synap API path.")

    def _post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._discover_api_suffix()
        response = self._client.post(self._build_url(path), json=payload)
        return self._parse_api_wrapper(response)

    def _post_multipart(
        self,
        path: str,
        *,
        data: dict[str, Any],
        files: dict[str, tuple[str, bytes, str]],
    ) -> dict[str, Any]:
        self._discover_api_suffix()
        response = self._client.post(self._build_url(path), data=data, files=files)
        return self._parse_api_wrapper(response)

    def _post_result(
        self,
        fid: str,
        *,
        page_number: int,
        output_type: OutputType,
    ) -> httpx.Response:
        self._discover_api_suffix()
        payload = {
            "api_key": self.api_key,
            "page_index": page_number,
            "type": output_type,
        }
        response = self._client.post(self._build_url(f"/result/{fid}"), json=payload)
        parsed_payload: Any | None = None
        try:
            parsed_payload = self._load_json_payload(response)
        except json.JSONDecodeError:
            parsed_payload = None

        if response.status_code >= 400:
            message = self._extract_message(parsed_payload, response.text)
            raise build_api_error(
                message,
                status_code=response.status_code,
                api_status=(
                    self._get_api_status(parsed_payload)
                    if isinstance(parsed_payload, dict)
                    else None
                ),
                payload=parsed_payload,
            )
        if self._looks_like_api_wrapper(parsed_payload):
            api_status = self._get_api_status(parsed_payload)
            if api_status is not None and api_status != 200:
                message = self._extract_message(parsed_payload, response.text)
                raise build_api_error(
                    message,
                    status_code=response.status_code,
                    api_status=api_status,
                    payload=parsed_payload,
                )
        return response

    def monitor(self) -> MonitorResult:
        """Check server health and cache the working API path."""

        payload = self._post_json("/monitor", {"api_key": self.api_key})
        return MonitorResult.model_validate(payload["result"])

    async def amonitor(self) -> MonitorResult:
        """Async wrapper for :meth:`monitor`."""

        return await asyncio.to_thread(self.monitor)

    def upload_file(self, file_path: str | Path) -> UploadResult:
        """Upload a document and receive a file id."""

        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"File does not exist or is not a regular file: {path}")
        data = {"api_key": self.api_key, "type": "upload"}
        files = {
            "file": (
                path.name,
                path.read_bytes(),
                "application/octet-stream",
            )
        }
        payload = self._post_multipart("/da", data=data, files=files)
        return UploadResult.model_validate(payload["result"])

    async def aupload_file(self, file_path: str | Path) -> UploadResult:
        """Async wrapper for :meth:`upload_file`."""

        return await asyncio.to_thread(self.upload_file, file_path)

    def get_file_status(self, fid: str) -> StatusResult:
        """Retrieve the conversion status for a file id."""

        payload = self._post_json(f"/filestatus/{fid}", {"api_key": self.api_key})
        return StatusResult.model_validate(payload["result"])

    async def aget_file_status(self, fid: str) -> StatusResult:
        """Async wrapper for :meth:`get_file_status`."""

        return await asyncio.to_thread(self.get_file_status, fid)

    def wait_for_completion(
        self,
        fid: str,
        *,
        timeout: float = 300.0,
        poll_interval: float = 2.0,
    ) -> StatusResult:
        """Poll until the conversion finishes or a timeout occurs."""

        deadline = time.monotonic() + timeout
        while True:
            status = self.get_file_status(fid)
            if status.filestatus == "SUCCESS":
                return status
            if status.filestatus in {"FAILED", "FAIL", "ERROR", "CANCELED"}:
                raise SynapDocuAnalyzerError(
                    f"Conversion for fid={fid} ended with terminal status {status.filestatus!r}."
                )
            if time.monotonic() >= deadline:
                raise build_api_error(
                    f"Timed out while waiting for fid={fid} to finish conversion.",
                    status_code=504,
                )
            time.sleep(poll_interval)

    async def await_for_completion(
        self,
        fid: str,
        *,
        timeout: float = 300.0,
        poll_interval: float = 2.0,
    ) -> StatusResult:
        """Async wrapper for :meth:`wait_for_completion`."""

        return await asyncio.to_thread(
            self.wait_for_completion,
            fid,
            timeout=timeout,
            poll_interval=poll_interval,
        )

    def get_page(
        self,
        fid: str,
        *,
        page_number: int,
        output_type: OutputType = "md",
        total_pages: int | None = None,
        source: str | None = None,
    ) -> PageResult:
        """Fetch a converted page using the verified 1-based page index contract."""

        if page_number < 1:
            raise ValueError("page_number must be >= 1 because the Synap API is 1-based.")

        response = self._post_result(fid, page_number=page_number, output_type=output_type)
        raw_payload: dict[str, Any] | list[Any] | None = None

        if output_type == "json":
            try:
                raw_payload = response.json()
                content = json.dumps(raw_payload, ensure_ascii=False, indent=2)
            except json.JSONDecodeError:
                content = response.text
        else:
            content = (
                response.text
                if response.text
                else response.content.decode("utf-8", errors="replace")
            )

        return PageResult(
            fid=fid,
            page_number=page_number,
            output_type=output_type,
            content=content,
            total_pages=total_pages,
            source=source,
            raw_payload=raw_payload,
        )

    async def aget_page(
        self,
        fid: str,
        *,
        page_number: int,
        output_type: OutputType = "md",
        total_pages: int | None = None,
        source: str | None = None,
    ) -> PageResult:
        """Async wrapper for :meth:`get_page`."""

        return await asyncio.to_thread(
            self.get_page,
            fid,
            page_number=page_number,
            output_type=output_type,
            total_pages=total_pages,
            source=source,
        )

    def process_file(
        self,
        file_path: str | Path,
        *,
        output_type: OutputType = "md",
        timeout: float = 300.0,
        poll_interval: float = 2.0,
    ) -> list[PageResult]:
        """Upload a file, wait for completion, and fetch every page result."""

        upload = self.upload_file(file_path)
        status = self.wait_for_completion(upload.fid, timeout=timeout, poll_interval=poll_interval)
        total_pages = status.total_pages or upload.total_pages
        if not total_pages:
            raise SynapDocuAnalyzerError(
                f"Synap did not report total_pages for fid={upload.fid}; cannot fetch results."
            )

        source = str(Path(file_path))
        return [
            self.get_page(
                upload.fid,
                page_number=page_number,
                output_type=output_type,
                total_pages=total_pages,
                source=source,
            )
            for page_number in range(1, total_pages + 1)
        ]

    async def aprocess_file(
        self,
        file_path: str | Path,
        *,
        output_type: OutputType = "md",
        timeout: float = 300.0,
        poll_interval: float = 2.0,
    ) -> list[PageResult]:
        """Async wrapper for :meth:`process_file`."""

        return await asyncio.to_thread(
            self.process_file,
            file_path,
            output_type=output_type,
            timeout=timeout,
            poll_interval=poll_interval,
        )
