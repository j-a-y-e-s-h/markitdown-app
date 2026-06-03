"""
Verification script:
1. Single real upload (smoke test)
2. 5 concurrent requests
3. 10 concurrent requests
Run from markitdown-app/ directory.
"""
import sys, os, time, json, hashlib, threading, urllib.request, urllib.error
sys.stdout.reconfigure(encoding='utf-8')

BASE = "http://localhost:8000"
PDF_SMALL = r"C:\Users\Admin\Downloads\MarkItDown_Test_BOQ.pdf"  # 2 pages - fast
PDF_MED   = r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\Agreement - MC_2026_0002 (1).pdf"

CHECKSUMS_PATH = os.path.join(os.path.dirname(__file__), "reference_outputs", "checksums.json")
with open(CHECKSUMS_PATH) as f:
    REFERENCE = json.load(f)

def upload_pdf(path: str, label: str = "") -> dict:
    """POST multipart/form-data to /api/convert. Returns timing + result dict."""
    filename = os.path.basename(path)
    boundary = "----VerifyBoundary1234567890"
    with open(path, "rb") as fh:
        file_bytes = fh.read()

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: application/pdf\r\n\r\n"
    ).encode() + file_bytes + (
        f"\r\n--{boundary}\r\n"
        f'Content-Disposition: form-data; name="llm_enabled"\r\n\r\nfalse'
        f"\r\n--{boundary}--\r\n"
    ).encode()

    req = urllib.request.Request(
        f"{BASE}/api/convert",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode())
        elapsed = time.perf_counter() - t0
        return {"ok": data["success"], "latency": elapsed, "label": label,
                "rows": data.get("quality_report", {}).get("rows", 0),
                "md5": hashlib.md5(data.get("markdown", "").encode()).hexdigest()}
    except Exception as e:
        elapsed = time.perf_counter() - t0
        return {"ok": False, "latency": elapsed, "label": label, "error": str(e)}


# ── 1. Single request smoke test ──────────────────────────────────────────────
print("=" * 60)
print("1. SINGLE REQUEST SMOKE TEST")
print("=" * 60)
result = upload_pdf(PDF_SMALL, "single")
status = "PASS" if result["ok"] else "FAIL"
print(f"[{status}] success={result['ok']}  latency={result['latency']:.2f}s  rows={result.get('rows', '?')}")
if not result["ok"]:
    print(f"  Error: {result.get('error')}")


# ── 2. Concurrent requests ────────────────────────────────────────────────────
def run_concurrent(n: int, path: str):
    print(f"\n{'=' * 60}")
    print(f"2/3. {n} CONCURRENT REQUESTS  ({os.path.basename(path)})")
    print("=" * 60)

    results = [None] * n
    def worker(i):
        results[i] = upload_pdf(path, f"req-{i+1}")

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(n)]
    wall_t0 = time.perf_counter()
    for t in threads: t.start()
    for t in threads: t.join()
    wall_elapsed = time.perf_counter() - wall_t0

    ok_count    = sum(1 for r in results if r and r["ok"])
    latencies   = [r["latency"] for r in results if r]
    avg_lat     = sum(latencies) / len(latencies) if latencies else 0
    max_lat     = max(latencies) if latencies else 0
    failures    = [r for r in results if r and not r["ok"]]

    print(f"Requests   : {n}")
    print(f"Successes  : {ok_count}/{n}")
    print(f"Failures   : {len(failures)}")
    print(f"Avg latency: {avg_lat:.2f}s")
    print(f"Max latency: {max_lat:.2f}s")
    print(f"Wall time  : {wall_elapsed:.2f}s  (serial equiv: {sum(latencies):.2f}s)")
    for f in failures:
        print(f"  FAIL {f['label']}: {f.get('error', 'unknown')}")
    return ok_count == n

run_concurrent(5, PDF_SMALL)
run_concurrent(10, PDF_SMALL)


# ── 3. Output identity check ──────────────────────────────────────────────────
print(f"\n{'=' * 60}")
print("3. EXTRACTION OUTPUT IDENTITY CHECK")
print("=" * 60)

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
from pipeline import process_pdf_document

PDFS = {
    "boq_test" : r"C:\Users\Admin\Downloads\MarkItDown_Test_BOQ.pdf",
    "gov_stress": r"C:\Users\Admin\Downloads\Government_Tender_BOQ_Stress_Test_60_Pages.pdf",
    "gujarati"  : r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\Agreement - MC_2026_0002 (1).pdf",
}

REF_DIR = os.path.join(os.path.dirname(__file__), "reference_outputs")
all_match = True

for key, path in PDFS.items():
    if not os.path.exists(path):
        print(f"[SKIP] {key}: file not found")
        continue
    md, report = process_pdf_document(path)
    current_md5 = hashlib.md5(md.encode("utf-8")).hexdigest()
    ref_md5 = REFERENCE.get(key, {}).get("md5", "")

    if current_md5 == ref_md5:
        print(f"[MATCH] {key}: md5={current_md5}  rows={report['rows']}  score={report['overall_score']}")
    else:
        all_match = False
        print(f"[DIFF]  {key}: current={current_md5}  reference={ref_md5}")
        # Show first differing line
        ref_file = os.path.join(REF_DIR, f"{key}.md")
        if os.path.exists(ref_file):
            with open(ref_file, encoding="utf-8") as f:
                ref_lines = f.readlines()
            curr_lines = md.splitlines(keepends=True)
            for i, (a, b) in enumerate(zip(ref_lines, curr_lines)):
                if a != b:
                    print(f"  First diff at line {i+1}:")
                    print(f"  REF : {repr(a[:120])}")
                    print(f"  NOW : {repr(b[:120])}")
                    break

print()
print("Identity check:", "ALL MATCH" if all_match else "DIFFERENCES FOUND")
