# Synap DocuAnalyzer API Contract

This package intentionally focuses on the smallest verified REST surface needed for a LangChain integration.

## Supported endpoints

### `POST /monitor`

- Request body: `{"api_key": "..."}`
- Used to verify connectivity and discover the working API prefix

### `POST /da`

- Multipart form fields: `file`, `api_key`, `type=upload`
- Returns a file identifier (`fid`) used by the polling and result endpoints

### `POST /filestatus/{fid}`

- Request body: `{"api_key": "..."}`
- Used to poll until conversion reaches `SUCCESS`

### `POST /result/{fid}`

- Request body: `{"api_key": "...", "page_index": 1, "type": "md|json|xml|latex"}`
- Returns a single converted page
- The server-side `page_index` contract is 1-based

## Compatibility behavior

- `langchain-synapsoft` auto-detects both root-style deployments such as `/monitor` and legacy `/api/monitor` deployments.
- The Python client exposes `page_number` as a 1-based value to match the verified server behavior.
- Loader metadata includes both `page_index` (0-based, for LangChain-style downstream metadata) and `page_number` (1-based, matching Synap responses).

## Error mapping

The client maps the verified status codes below to typed exceptions:

- `400` -> `SynapBadRequestError`
- `401` -> `SynapAuthenticationError`
- `402` -> `SynapLicenseError`
- `404` -> `SynapNotFoundError`
- `415` -> `SynapUnsupportedFormatError`
- `423` -> `SynapDrmProtectedError`
- `503` -> `SynapServiceUnavailableError`
- `504` -> `SynapTimeoutError`
- `511` -> `SynapDocumentEncryptedError`
- `550` -> `SynapQueueFullError`

## Deliberately out of scope for `0.1.0`

- asset ZIP download flows
- remote delete endpoints
- vendor-specific request parameters outside the verified upload/poll/result flow
