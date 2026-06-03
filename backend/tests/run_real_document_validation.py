import os
import sys
import fitz
import re
import json

# Add parent directory to path so we can import backend modules
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))

from unicode_handler import repair_indic_text, count_misplaced_matras
from corruption_detector import detect_page_corruption
from table_reconstructor import parse_markdown_table, table_regex
from boq_validator import validate_boq_table

# Force stdout to UTF-8 on Windows
try:
    sys.stdout.reconfigure(encoding='utf-8')
except AttributeError:
    pass

def run_real_document_validation():
    print("=====================================================")
    print("      Real-World Document Validation & Hardening     ")
    print("=====================================================")
    
    # Define our 25 real-world documents by category
    documents = {
        "boq": [
            r"C:\Users\Admin\Downloads\Government_Tender_BOQ_Stress_Test_60_Pages.pdf",
            r"C:\Users\Admin\Downloads\MarkItDown_Hard_Test_BOQ.pdf",
            r"C:\Users\Admin\Downloads\MarkItDown_Test_BOQ.pdf",
            r"C:\Users\Admin\Downloads\aa vasani challan.pdf",
            r"C:\Users\Admin\Desktop\data\Reports\07_01_2026\Cash_Bank_07_01_2026.pdf"
        ],
        "scanned": [
            r"C:\Users\Admin\Downloads\DocScanner Apr 17, 2026 5-25 PM.pdf",
            r"C:\Users\Admin\Downloads\HD_tax_invoice_clean.pdf",
            r"C:\Users\Admin\Downloads\WhatsApp Image 2026-04-16 at 3.11.06 PM (1).pdf",
            r"C:\Users\Admin\Downloads\ALL challan\ALL challan\Aa Vasani (1).pdf",
            r"C:\Users\Admin\Downloads\SiteMap_Muthiya_Lake_2026-05-01 (13).pdf"
        ],
        "hindi": [
            r"C:\Users\Admin\Desktop\FILES\HR WORD\Jay Khodiyar Enterprise - साइट सुरक्षा पोस्टर.pdf",
            r"C:\Users\Admin\Desktop\FILES\HR WORD\JKE_Site_Safety_Posters.pdf",
            r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Desktop\FILES\HR WORD\Jay Khodiyar Enterprise - साइट सुरक्षा पोस्टर.pdf",
            r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Desktop\FILES\HR WORD\JKE_Site_Safety_Posters.pdf",
            r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\JKE_Site_Safety_Posters.html.pdf"
        ],
        "gujarati": [
            r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\Agreement - MC_2026_0002 (1).pdf",
            r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\Agreement - MC_2026_0004.pdf",
            r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\Agreement - MC_2026_0005.pdf",
            r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\Agreement - MC_2026_0010.pdf",
            r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\SPORTS_REPORT.pdf"
        ],
        "mixed": [
            r"C:\Users\Admin\Desktop\FILES\HR WORD\Jay Khodiyar Enterprise - साइट सुरक्षा पोस्टर.pdf",
            r"C:\Users\Admin\Desktop\FILES\HR WORD\JKE_Site_Safety_Posters.pdf",
            r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\Agreement - MC_2026_0002 (2).pdf",
            r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\Agreement - MC_2026_0004 (1).pdf",
            r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\Agreement - MC_2026_0010 (1).pdf"
        ]
    }
    
    validation_reports = {}
    snippets_collected = []
    
    for category, paths in documents.items():
        print(f"\n--- Category: {category.upper()} ---")
        validation_reports[category] = []
        
        for path in paths:
            if not os.path.exists(path):
                print(f"Skipping (not found): {path}")
                continue
                
            doc = fitz.open(path)
            num_pages = len(doc)
            
            total_rows = 0
            all_missing = []
            all_duplicates = []
            
            unicode_errors_before = 0
            unicode_errors_after = 0
            ocr_pages_triggered = 0
            
            # Walk page-by-page to collect metrics
            for page_num in range(num_pages):
                page = doc.load_page(page_num)
                
                # Check for scanned indicators
                has_graphics = len(page.get_images()) > 0 or len(page.get_drawings()) > 0
                raw_text = page.get_text("text")
                
                # Detect corruption and OCR fallback triggers
                cleaned_raw = raw_text.strip()
                if not cleaned_raw and has_graphics:
                    ocr_pages_triggered += 1
                else:
                    # Run soft check on text corruption
                    # (simulate pipeline trigger score > 0.25 or unicode < 0.85)
                    c_stats = detect_page_corruption(raw_text, page_num + 1, has_graphics)
                    if c_stats["requires_ocr"]:
                        ocr_pages_triggered += 1
                
                # Matra error counts
                errs_before = count_misplaced_matras(raw_text)
                unicode_errors_before += errs_before
                
                repaired_text = repair_indic_text(raw_text)
                errs_after = count_misplaced_matras(repaired_text)
                unicode_errors_after += errs_after
                
                # If repair changed the matra position, collect the text snippet
                if errs_before > errs_after:
                    # Find first difference context
                    # E.g. find where repaired text diverges or where we successfully reordered U+093F/U+0ABF
                    # Let's extract words containing Indic script that changed
                    words_raw = raw_text.split()
                    words_repaired = repaired_text.split()
                    for wr, wt in zip(words_raw, words_repaired):
                        if wr != wt and count_misplaced_matras(wr) > count_misplaced_matras(wt):
                            snippets_collected.append({
                                "file_name": os.path.basename(path),
                                "page": page_num + 1,
                                "before": wr,
                                "after": wt
                            })
                            break
                            
                # Check tables
                tables = page.find_tables()
                if tables.tables:
                    for table in tables.tables:
                        grid = table.extract()
                        if grid and len(grid) > 1:
                            total_rows += len(grid) - 1
                            headers = [str(c or "").strip() for c in grid[0]]
                            rows = [[str(c or "").strip() for c in r] for r in grid[1:]]
                            boq_res = validate_boq_table(headers, rows)
                            all_missing.extend(boq_res["missing_rows"])
                            all_duplicates.extend(boq_res["duplicate_rows"])
                            
            doc.close()
            
            # Simple accuracy score logic (penalize by unicode errors and missing items)
            base_score = 100
            if unicode_errors_after > 0:
                base_score -= 10
            base_score -= len(all_missing) * 2
            base_score -= len(all_duplicates) * 2
            accuracy_score = max(0, min(100, base_score))
            
            report = {
                "file_name": os.path.basename(path),
                "pages": num_pages,
                "rows_detected": total_rows,
                "missing_rows": all_missing[:10], # Cap display count
                "duplicate_rows": all_duplicates[:10],
                "unicode_errors_before": unicode_errors_before,
                "unicode_errors_after": unicode_errors_after,
                "ocr_pages_triggered": ocr_pages_triggered,
                "accuracy_score": accuracy_score
            }
            
            validation_reports[category].append(report)
            
            print(f"File: {report['file_name']}")
            print(f"  Pages: {report['pages']} | Rows: {report['rows_detected']}")
            print(f"  Unicode errors [Before: {report['unicode_errors_before']} | After: {report['unicode_errors_after']}]")
            print(f"  OCR Pages: {report['ocr_pages_triggered']} | Accuracy: {report['accuracy_score']}%")
            if report['missing_rows']:
                print(f"  Missing rows found: {len(report['missing_rows'])}")
            if report['duplicate_rows']:
                print(f"  Duplicate rows found: {len(report['duplicate_rows'])}")
                
    # Print the snippets collected
    print("\n=================== VERIFIED INDIC CORRECTION SNIPPETS ===================")
    for snip in snippets_collected[:15]: # Show up to 15
        print(f"File: {snip['file_name']} (Page {snip['page']})")
        print(f"  Before Fix: {repr(snip['before'].encode('utf-8'))} -> {snip['before']}")
        print(f"  After Fix:  {repr(snip['after'].encode('utf-8'))} -> {snip['after']}")
        print()
        
    # Save validation results to JSON
    out_path = r"backend\tests\real_document_benchmark_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({
            "reports": validation_reports,
            "snippets": snippets_collected
        }, f, indent=2)
    print(f"Real-world document benchmark results saved to: {out_path}")
    print("=====================================================")

if __name__ == "__main__":
    run_real_document_validation()
