# Contributing

Thanks for contributing to `langchain-synapsoft`.

## Local setup

Create a virtual environment and install the development dependencies:

```bash
python -m venv .venv
python -m pip install -U pip
python -m pip install -e ".[dev]"
```

## Validation

Run the unit test and lint checks before opening a pull request:

```bash
python -m ruff check .
python -m pytest -q -m "not live_server"
python -m build
python -m twine check dist/*
```

The live integration path is intentionally opt-in. To run it, set:

- `SYNAP_DA_BASE_URL`
- `SYNAP_DA_API_KEY`
- `SYNAP_SAMPLE_FILE`

Then run:

```bash
python -m pytest -q -m live_server
synap-docuanalyzer-smoke --sample-file "$SYNAP_SAMPLE_FILE"
```

## Pull requests

- Keep the public API surface small and documented.
- Add or update tests for behavior changes.
- Avoid checking in build artifacts, virtual environments, or internal research files.
- Do not hardcode credentials, customer endpoints, or sample secrets.
- If you expand the supported REST surface, update [docs/API_CONTRACT.md](docs/API_CONTRACT.md).
