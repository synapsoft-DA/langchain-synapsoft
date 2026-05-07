"""Command-line helpers for the Synap DocuAnalyzer integration."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from .client import SynapDocuAnalyzerClient


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a live Synap DocuAnalyzer smoke test.")
    parser.add_argument("--base-url", default=os.environ.get("SYNAP_DA_BASE_URL"))
    parser.add_argument("--api-key", default=os.environ.get("SYNAP_DA_API_KEY"))
    parser.add_argument("--sample-file", required=True)
    parser.add_argument("--output-type", default="md", choices=["md", "json", "xml", "latex"])
    parser.add_argument("--timeout", type=float, default=300.0)
    parser.add_argument("--poll-interval", type=float, default=2.0)
    parser.add_argument(
        "--insecure",
        action="store_true",
        help="Disable TLS certificate verification for smoke testing.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    args = build_parser().parse_args(argv)
    if not args.base_url or not args.api_key:
        raise SystemExit("base-url/api-key are required via flags or environment variables.")

    client = SynapDocuAnalyzerClient(
        base_url=args.base_url,
        api_key=args.api_key,
        verify_ssl=not args.insecure,
    )
    print("Checking server monitor...")
    monitor = client.monitor()
    print(f"Monitor OK: version={monitor.version!r} queue={monitor.work_queue!r}")

    path = Path(args.sample_file)
    print(f"Processing {path} ...")
    pages = client.process_file(
        path,
        output_type=args.output_type,
        timeout=args.timeout,
        poll_interval=args.poll_interval,
    )
    print(f"Received {len(pages)} page(s)")
    print("--- First page preview ---")
    print(pages[0].content[:800])
    return 0
