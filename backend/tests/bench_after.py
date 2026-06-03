import sys, os, time, tracemalloc
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
from pipeline import process_pdf_document

# Use a PDF with many PyMuPDF-detectable table pages
PDF = r"C:\Users\Admin\Desktop\FILES\HR WORD\JKE_Site_Safety_Posters.pdf"
if not os.path.exists(PDF):
    print("PDF NOT FOUND"); sys.exit(1)

tracemalloc.start()
snap1 = tracemalloc.take_snapshot()
t0 = time.perf_counter()
md, report = process_pdf_document(PDF)
t1 = time.perf_counter()
snap2 = tracemalloc.take_snapshot()
mem_mb = sum(s.size_diff for s in snap2.compare_to(snap1, "lineno")) / 1024 / 1024
tracemalloc.stop()

print("=== AFTER FIXES (JKE_Site_Safety_Posters.pdf, 5 table pages) ===")
print(f"Pages  : {report['pages']}")
print(f"Rows   : {report['rows']}")
print(f"Time   : {t1-t0:.3f}s")
print(f"MemDelt: {mem_mb:.2f} MB")
