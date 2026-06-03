"""
Generates reference extraction outputs for 3 PDFs to compare before/after.
Run from markitdown-app/ directory.
"""
import sys, os, hashlib, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
from pipeline import process_pdf_document

PDFS = {
    "boq_test": r"C:\Users\Admin\Downloads\MarkItDown_Test_BOQ.pdf",
    "gov_stress": r"C:\Users\Admin\Downloads\Government_Tender_BOQ_Stress_Test_60_Pages.pdf",
    "gujarati": r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\Agreement - MC_2026_0002 (1).pdf",
}

OUT_DIR = os.path.join(os.path.dirname(__file__), "reference_outputs")
os.makedirs(OUT_DIR, exist_ok=True)

results = {}
for key, path in PDFS.items():
    if not os.path.exists(path):
        print(f"MISSING: {path}")
        continue
    md, report = process_pdf_document(path)
    out_file = os.path.join(OUT_DIR, f"{key}.md")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(md)
    md5 = hashlib.md5(md.encode("utf-8")).hexdigest()
    results[key] = {"rows": report["rows"], "score": report["overall_score"], "md5": md5}
    print(f"{key}: rows={report['rows']} score={report['overall_score']} md5={md5}")

with open(os.path.join(OUT_DIR, "checksums.json"), "w") as f:
    json.dump(results, f, indent=2)
print("Reference outputs saved.")
