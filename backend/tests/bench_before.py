import sys, time, tracemalloc, os
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
from pipeline import process_pdf_document

PDF = r"C:\Users\Admin\Downloads\Government_Tender_BOQ_Stress_Test_60_Pages.pdf"
if not os.path.exists(PDF):
    print("PDF NOT FOUND")
    sys.exit(1)

tracemalloc.start()
snap1 = tracemalloc.take_snapshot()
t0 = time.perf_counter()
md, report = process_pdf_document(PDF)
t1 = time.perf_counter()
snap2 = tracemalloc.take_snapshot()

total_delta_mb = sum(s.size_diff for s in snap2.compare_to(snap1, "lineno")) / 1024 / 1024
tracemalloc.stop()

print("=== BEFORE FIXES ===")
print(f"Pages  : {report['pages']}")
print(f"Rows   : {report['rows']}")
print(f"Time   : {t1-t0:.2f}s")
print(f"MemDelt: {total_delta_mb:.2f} MB")
