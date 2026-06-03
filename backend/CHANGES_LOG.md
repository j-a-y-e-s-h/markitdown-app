# Production Hardening Change Log
Date: 2026-06-03

---

## TASK 1 — Safe Resource Cleanup (pipeline.py)

### Problem
`doc = fitz.open()` called before `try:` block.
`pdf_plumber_doc = pdfplumber.open()` called after `fitz.open()` but outside `try:`.

If either open failed → `finally:` would raise `UnboundLocalError` masking the real exception.
If `fitz.open` succeeded but `pdfplumber.open` failed → `doc` file descriptor leaked.

### Fix (pipeline.py)
- OLD: `doc = fitz.open(pdf_path)` → outside try
- OLD: `pdf_plumber_doc = pdfplumber.open(pdf_path)` → outside try, after fitz.open
- OLD: `finally: doc.close(); pdf_plumber_doc.close()` → crashes if vars unbound

- NEW: `doc = None; pdf_plumber_doc = None` → safe init before try
- NEW: Each open wrapped in its own try/except raising `RuntimeError(...) from e`
- NEW: `finally:` checks `if doc is not None:` and `if pdf_plumber_doc is not None:` with nested try/except pass

---

## TASK 2 — File Upload Limits (app.py)

### Problem
No file size check → any size file accepted → disk exhaustion DoS possible.
No MIME type check → any file type accepted.

### Fix (app.py)
Added at top of module:
- `MAX_UPLOAD_BYTES = 50 * 1024 * 1024`  (50 MB)
- `ALLOWED_MIME_TYPES = { "application/pdf", ... }` (set of 14 types)

Added at start of `convert_file()`, before temp file creation:
- MIME guard: reads `file.content_type`, strips charset suffix, checks against `ALLOWED_MIME_TYPES` → returns HTTP 415 if unknown
- Size guard: `file.file.read(MAX_UPLOAD_BYTES + 1)` → returns HTTP 413 if over limit
- Temp file is written from in-memory `file_bytes` (already read), not from stream

---

## TASK 3 — OpenAI Timeout Protection (ocr_engine.py)

### Problem
`client.chat.completions.create()` had no timeout argument.
Hung OpenAI requests blocked worker threads indefinitely.

### Fix (ocr_engine.py)
- Added `import logging` and `import openai`
- Added `OCR_REQUEST_TIMEOUT_SECONDS = 90`
- Added `timeout=OCR_REQUEST_TIMEOUT_SECONDS` to `client.chat.completions.create()`
- Wrapped call in try/except:
  - `openai.APITimeoutError` → logs error, raises `RuntimeError` with clear message
  - `openai.APIError` → logs error, raises `RuntimeError` with cause chained

---

## Verification Results (2026-06-03)

| Test | Result |
|---|---|
| fitz.open failure → RuntimeError, no leak | PASS |
| pdfplumber.open failure → RuntimeError, no leak | PASS |
| >50 MB upload → HTTP 413 | PASS |
| Disallowed MIME type → HTTP 415 | PASS |
| OCR timeout → RuntimeError("timed out") | PASS |
| OCR_REQUEST_TIMEOUT_SECONDS == 90 | PASS |
| 10 concurrent requests, 10/10 OK, wall=2.2s | PASS |
| Regression boq_test MD5 identity | PASS |
| Regression gov_stress MD5 identity | PASS |
| Regression gujarati MD5 identity | PASS |

**TOTAL: 10/10 PASS**
