import sys, os, time
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
from pipeline import process_pdf_document

PDF = r"C:\Users\Admin\Downloads\19-05 aa vasani.pdf"
if not os.path.exists(PDF):
    print("PDF NOT FOUND"); sys.exit(1)

t0 = time.perf_counter()
md, report = process_pdf_document(PDF)
t1 = time.perf_counter()

print("=== AFTER FIXES (19-05 aa vasani.pdf, 14 table pages) ===")
print(f"Pages  : {report['pages']}")
print(f"Rows   : {report['rows']}")
print(f"Time   : {t1-t0:.3f}s")
print(f"Score  : {report['overall_score']}")
