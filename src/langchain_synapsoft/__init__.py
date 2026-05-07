"""LangChain integration for Synap DocuAnalyzer."""

from .client import SynapDocuAnalyzerClient
from .exceptions import (
    SynapApiError,
    SynapAuthenticationError,
    SynapBadRequestError,
    SynapDocuAnalyzerError,
    SynapDocumentEncryptedError,
    SynapDrmProtectedError,
    SynapLicenseError,
    SynapNotFoundError,
    SynapQueueFullError,
    SynapServiceUnavailableError,
    SynapTimeoutError,
    SynapUnsupportedFormatError,
)
from .types import MonitorResult, OutputType, PageResult, StatusResult, UploadResult

__all__ = [
    "MonitorResult",
    "OutputType",
    "PageResult",
    "StatusResult",
    "SynapApiError",
    "SynapAuthenticationError",
    "SynapBadRequestError",
    "SynapDocuAnalyzerClient",
    "SynapDocuAnalyzerError",
    "SynapDocuAnalyzerLoader",
    "SynapDocuAnalyzerTool",
    "SynapDocuAnalyzerToolInput",
    "SynapDocumentEncryptedError",
    "SynapDrmProtectedError",
    "SynapLicenseError",
    "SynapNotFoundError",
    "SynapQueueFullError",
    "SynapServiceUnavailableError",
    "SynapTimeoutError",
    "SynapUnsupportedFormatError",
    "UploadResult",
    "smoke_test_main",
]

__version__ = "0.1.0"


def __getattr__(name: str) -> object:
    if name == "SynapDocuAnalyzerLoader":
        from .loader import SynapDocuAnalyzerLoader

        return SynapDocuAnalyzerLoader
    if name in {"SynapDocuAnalyzerTool", "SynapDocuAnalyzerToolInput"}:
        from .tool import SynapDocuAnalyzerTool, SynapDocuAnalyzerToolInput

        return {
            "SynapDocuAnalyzerTool": SynapDocuAnalyzerTool,
            "SynapDocuAnalyzerToolInput": SynapDocuAnalyzerToolInput,
        }[name]
    if name == "smoke_test_main":
        from .cli import main

        return main
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
