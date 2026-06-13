# webhook-inspector

A lightweight HTTP server that captures incoming POST requests and saves their contents to disk, extracting any credentials or sensitive tokens found in the payload.

## What it does

- Listens for POST requests on `/envio`
- For each request, creates a timestamped folder under `recebidos/` containing:
  - `headers.txt` — all request headers
  - `body.txt` — raw request body
  - `credentials.txt` — any credentials/tokens identified in headers, query string, or body
  - `timestamp.txt` — exact time of receipt
- Detects sensitive fields by name (tokens, secrets, API keys, passwords, etc.) across JSON, form-encoded, and raw body formats

## Running

```bash
python server.py
```

Server starts on `http://localhost:8765/envio`.

## Requirements

Python 3.10+, no external dependencies.
