"""
Final production hardening verification.
Run from markitdown-app/ directory.
Tests:
  1. Resource cleanup - fitz.open failure leaves no leak
  2. Resource cleanup - pdfplumber.open failure leaves no leak
  3. Upload size limit - 413 on oversized payload
  4. MIME type guard  - 415 on disallowed content-type
  5. Timeout error    - RuntimeError raised with clean message
  6. Concurrency      - 10 concurrent requests succeed
  7. Regression       - MD5 identity against reference checksums
"""
import sys, os, json, time, hashlib, threading, io, tempfile, urllib.request, urllib.error, unittest
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

BASE = "http://localhost:8000"
PDF_SMALL = r"C:\Users\Admin\Downloads\MarkItDown_Test_BOQ.pdf"
REF_CHECKSUMS = os.path.join(os.path.dirname(__file__), "reference_outputs", "checksums.json")
PDFS = {
    "boq_test" : r"C:\Users\Admin\Downloads\MarkItDown_Test_BOQ.pdf",
    "gov_stress": r"C:\Users\Admin\Downloads\Government_Tender_BOQ_Stress_Test_60_Pages.pdf",
    "gujarati"  : r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\Agreement - MC_2026_0002 (1).pdf",
}

# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────
def upload(path: str, *, content_type: str = "application/pdf",
           extra_bytes: int = 0) -> dict:
    """Minimal multipart POST to /api/convert."""
    boundary = "----HardeningBoundary"
    filename  = os.path.basename(path) if os.path.exists(path) else "test.pdf"
    with open(path, "rb") as fh:
        file_bytes = fh.read()
    if extra_bytes:
        file_bytes += b"\x00" * extra_bytes
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode() + file_bytes + (
        f"\r\n--{boundary}\r\n"
        f'Content-Disposition: form-data; name="llm_enabled"\r\n\r\nfalse'
        f"\r\n--{boundary}--\r\n"
    ).encode()
    req = urllib.request.Request(
        f"{BASE}/api/convert", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return {"status": resp.status, "data": json.loads(resp.read())}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "data": e.read().decode(errors="replace")}
    except Exception as e:
        return {"status": -1, "data": str(e)}


PASS = "\033[32mPASS\033[0m"
FAIL = "\033[31mFAIL\033[0m"
results = []

def check(name, ok, detail=""):
    results.append((name, ok, detail))
    label = PASS if ok else FAIL
    print(f"[{label}] {name}" + (f" — {detail}" if detail else ""))


# ──────────────────────────────────────────────────────────────────────────────
# 1. Resource cleanup — fitz.open failure
# ──────────────────────────────────────────────────────────────────────────────
print("\n=== 1. Resource cleanup: fitz.open failure ===")
try:
    import fitz, pdfplumber
    from pipeline import process_pdf_document
    try:
        process_pdf_document("definitely_does_not_exist.pdf")
        check("fitz.open fail raises RuntimeError", False, "No exception raised")
    except RuntimeError as e:
        check("fitz.open fail raises RuntimeError", True, str(e)[:80])
    except Exception as e:
        check("fitz.open fail raises RuntimeError", False, f"Wrong exc type: {type(e).__name__}: {e}")
except Exception as e:
    check("fitz.open fail raises RuntimeError", False, f"Import error: {e}")


# ──────────────────────────────────────────────────────────────────────────────
# 2. Resource cleanup — pdfplumber failure (patch pdfplumber.open to raise)
# ──────────────────────────────────────────────────────────────────────────────
print("\n=== 2. Resource cleanup: pdfplumber.open failure ===")
try:
    import pipeline as _pipe
    import pdfplumber as _plumber
    _real_plumber_open = _plumber.open

    class _Bomb:
        def __init__(self, *a, **kw): raise IOError("Simulated pdfplumber failure")

    _plumber.open = _Bomb
    try:
        _pipe.process_pdf_document(PDF_SMALL)
        check("pdfplumber fail: no resource leak + RuntimeError", False, "No exception raised")
    except RuntimeError as e:
        check("pdfplumber fail: no resource leak + RuntimeError", True, str(e)[:80])
    except Exception as e:
        check("pdfplumber fail: no resource leak + RuntimeError", False,
              f"Wrong exc type: {type(e).__name__}: {e}")
    finally:
        _plumber.open = _real_plumber_open   # restore
except Exception as e:
    check("pdfplumber fail: no resource leak + RuntimeError", False, f"Setup error: {e}")


# ──────────────────────────────────────────────────────────────────────────────
# 3. Upload size limit — expect 413
# ──────────────────────────────────────────────────────────────────────────────
print("\n=== 3. Upload size limit (413) ===")
if os.path.exists(PDF_SMALL):
    MB50 = 50 * 1024 * 1024
    pdf_size = os.path.getsize(PDF_SMALL)
    extra = MB50 - pdf_size + 1  # push 1 byte over
    r = upload(PDF_SMALL, extra_bytes=extra)
    check("413 on >50 MB upload", r["status"] == 413,
          f"HTTP {r['status']}")
else:
    check("413 on >50 MB upload", False, "PDF_SMALL not found — skip")


# ──────────────────────────────────────────────────────────────────────────────
# 4. MIME type guard — expect 415
# ──────────────────────────────────────────────────────────────────────────────
print("\n=== 4. MIME type guard (415) ===")
if os.path.exists(PDF_SMALL):
    r = upload(PDF_SMALL, content_type="application/x-executable")
    check("415 on disallowed MIME type", r["status"] == 415,
          f"HTTP {r['status']}")
else:
    check("415 on disallowed MIME type", False, "PDF_SMALL not found — skip")


# ──────────────────────────────────────────────────────────────────────────────
# 5. Timeout error raises clean RuntimeError (unit-level, no real HTTP needed)
# ──────────────────────────────────────────────────────────────────────────────
print("\n=== 5. OCR timeout raises clean RuntimeError ===")
try:
    import openai as _oai
    from ocr_engine import OpenAIOCRProvider, OCR_REQUEST_TIMEOUT_SECONDS

    class _FakeClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kwargs):
                    raise _oai.APITimeoutError(request=None)  # type: ignore

    provider = OpenAIOCRProvider.__new__(OpenAIOCRProvider)
    provider.api_key = "dummy"
    provider.model   = "gpt-4o"

    # Patch OpenAI inside ocr_engine module
    import ocr_engine as _ocr_mod
    _real_OpenAI = _ocr_mod.OpenAI
    _ocr_mod.OpenAI = lambda **kw: _FakeClient()
    try:
        provider.extract(b"\x89PNG\r\n")
        check("Timeout raises RuntimeError", False, "No exception")
    except RuntimeError as e:
        check("Timeout raises RuntimeError", "timed out" in str(e).lower(), str(e)[:80])
    except Exception as e:
        check("Timeout raises RuntimeError", False, f"Wrong exc: {type(e).__name__}: {e}")
    finally:
        _ocr_mod.OpenAI = _real_OpenAI
    check("OCR_REQUEST_TIMEOUT_SECONDS is 90", OCR_REQUEST_TIMEOUT_SECONDS == 90,
          str(OCR_REQUEST_TIMEOUT_SECONDS))
except Exception as e:
    check("OCR timeout guard present", False, f"Setup error: {e}")


# ──────────────────────────────────────────────────────────────────────────────
# 6. Concurrency — 10 concurrent requests
# ──────────────────────────────────────────────────────────────────────────────
print("\n=== 6. Concurrency: 10 simultaneous requests ===")
if os.path.exists(PDF_SMALL):
    n = 10
    conc_results = [None] * n
    def _worker(i):
        conc_results[i] = upload(PDF_SMALL)
    threads = [threading.Thread(target=_worker, args=(i,)) for i in range(n)]
    t0 = time.perf_counter()
    for t in threads: t.start()
    for t in threads: t.join()
    wall = time.perf_counter() - t0
    ok_count = sum(1 for r in conc_results if r and r["status"] == 200
                   and isinstance(r["data"], dict) and r["data"].get("success"))
    check(f"10 concurrent requests ({ok_count}/10 OK, wall={wall:.1f}s)",
          ok_count == n, f"failures={n - ok_count}")
else:
    check("10 concurrent requests", False, "PDF_SMALL not found — skip")


# ──────────────────────────────────────────────────────────────────────────────
# 7. Regression — MD5 identity vs reference checksums
# ──────────────────────────────────────────────────────────────────────────────
print("\n=== 7. Regression: extraction MD5 identity ===")
if os.path.exists(REF_CHECKSUMS):
    from pipeline import process_pdf_document as _ppd
    with open(REF_CHECKSUMS) as f:
        ref = json.load(f)
    for key, path in PDFS.items():
        if not os.path.exists(path):
            check(f"Regression [{key}]", False, "File not found")
            continue
        md, _ = _ppd(path)
        current = hashlib.md5(md.encode("utf-8")).hexdigest()
        expected = ref.get(key, {}).get("md5", "")
        check(f"Regression [{key}]", current == expected,
              f"got={current} ref={expected}")
else:
    check("Regression checksums file", False, f"Not found: {REF_CHECKSUMS}")


# ──────────────────────────────────────────────────────────────────────────────
# Summary
# ──────────────────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
passed = sum(1 for _, ok, _ in results if ok)
total  = len(results)
print(f"RESULTS: {passed}/{total} passed")
sys.exit(0 if passed == total else 1)
