"""Exception hierarchy for the Synap DocuAnalyzer integration."""

from __future__ import annotations

from typing import Any


class SynapDocuAnalyzerError(Exception):
    """Base exception for the integration."""


class SynapApiError(SynapDocuAnalyzerError):
    """Error returned by the Synap API."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        api_status: int | None = None,
        payload: Any | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.api_status = api_status
        self.payload = payload


class SynapBadRequestError(SynapApiError):
    """The request body or parameters were invalid."""


class SynapAuthenticationError(SynapApiError):
    """Authentication failed."""


class SynapLicenseError(SynapApiError):
    """License validation failed."""


class SynapNotFoundError(SynapApiError):
    """A remote resource was not found."""


class SynapUnsupportedFormatError(SynapApiError):
    """The document format is not supported."""


class SynapDrmProtectedError(SynapApiError):
    """The document is DRM-protected."""


class SynapServiceUnavailableError(SynapApiError):
    """The service is temporarily unavailable."""


class SynapTimeoutError(SynapApiError):
    """The conversion did not complete in time."""


class SynapDocumentEncryptedError(SynapApiError):
    """The document is encrypted and cannot be converted."""


class SynapQueueFullError(SynapApiError):
    """The server queue is full."""


def build_api_error(
    message: str,
    *,
    status_code: int | None = None,
    api_status: int | None = None,
    payload: Any | None = None,
) -> SynapApiError:
    """Map a response status to a specific exception class."""

    code = api_status if api_status is not None and api_status != 200 else status_code
    mapping: dict[int, type[SynapApiError]] = {
        400: SynapBadRequestError,
        401: SynapAuthenticationError,
        402: SynapLicenseError,
        404: SynapNotFoundError,
        415: SynapUnsupportedFormatError,
        423: SynapDrmProtectedError,
        503: SynapServiceUnavailableError,
        504: SynapTimeoutError,
        511: SynapDocumentEncryptedError,
        550: SynapQueueFullError,
    }
    error_cls = mapping.get(code or 0, SynapApiError)
    return error_cls(
        message,
        status_code=status_code,
        api_status=api_status,
        payload=payload,
    )
