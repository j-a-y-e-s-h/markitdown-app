import os
import sys
import time
import tracemalloc
import json
import re

# Add parent app directory to path so we can import backend modules
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
try:
    sys.stdout.reconfigure(encoding='utf-8')
except AttributeError:
    pass

from pipeline import process_pdf_document
from unicode_handler import repair_indic_text, calculate_unicode_quality_score
from corruption_detector import detect_page_corruption
from table_reconstructor import parse_markdown_table, table_regex
from boq_validator import validate_boq_table

def measure_pipeline_on_pdf(pdf_path: str):
    tracemalloc.start()
    start_time = time.time()
    
    # We run without LLM first (since API key is not configured)
    markdown_content, quality_report = process_pdf_document(
        pdf_path,
        llm_enabled=False,
        openai_api_key=None
    )
    
    elapsed_time = time.time() - start_time
    current_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    # Verify unicode errors in final markdown (misplaced matras that are not preceded by a consonant)
    hindi_error_pattern = re.compile(r'(?:^|\s|[^\u0915-\u0939\u0958-\u095f\u094d])\u093f')
    guj_error_pattern = re.compile(r'(?:^|\s|[^\u0a95-\u0ab9\u0acd])\u0abf')
    
    unicode_errors = 0
    if hindi_error_pattern.search(markdown_content):
        unicode_errors += 1
    if guj_error_pattern.search(markdown_content):
        unicode_errors += 1
        
    return {
        "markdown": markdown_content,
        "quality_report": quality_report,
        "processing_time": round(elapsed_time, 4),
        "peak_memory_mb": round(peak_mem / (1024 * 1024), 2),
        "unicode_errors": unicode_errors
    }

def run_all_audit_benchmarks():
    print("=====================================================")
    print("      MarkItDown Production Audit Benchmarks         ")
    print("=====================================================")
    
    pdf_dir = "backend/tests/fixtures"
    pdf_files = {
        "hindi": "hindi_test.pdf",
        "gujarati": "gujarati_test.pdf",
        "corrupted_font": "corrupted_font_test.pdf",
        "scanned": "scanned_test.pdf",
        "large_boq": "large_boq_test.pdf"
    }
    
    results = {}
    
    for key, filename in pdf_files.items():
        path = os.path.join(pdf_dir, filename)
        if not os.path.exists(path):
            print(f"File not found: {path}")
            continue
            
        print(f"Running pipeline on: {filename}...")
        res = measure_pipeline_on_pdf(path)
        results[key] = res
        
        print(f"  - Pages: {res['quality_report']['pages']}")
        print(f"  - Rows: {res['quality_report']['rows']}")
        print(f"  - Time: {res['processing_time']}s")
        print(f"  - Memory: {res['peak_memory_mb']} MB")
        print(f"  - Overall Quality Score: {res['quality_report']['overall_score']}%")
        print(f"  - OCR Triggered Pages: {res['quality_report']['ocr_pages']}")
        print()
        
    # Compile a master benchmark report JSON
    master_report = {
        "large_boq": {
            "rows_extracted": results["large_boq"]["quality_report"]["rows"],
            "missing_rows": len(results["large_boq"]["quality_report"]["missing_rows"]),
            "duplicate_rows": len(results["large_boq"]["quality_report"]["duplicate_rows"]),
            "column_shift_errors": len(results["large_boq"]["quality_report"]["column_shift_errors"]),
            "unicode_errors": results["large_boq"]["unicode_errors"],
            "ocr_pages": len(results["large_boq"]["quality_report"]["ocr_pages"]),
            "processing_time": results["large_boq"]["processing_time"],
            "memory_usage": results["large_boq"]["peak_memory_mb"]
        },
        "scanned": {
            "rows_extracted": results["scanned"]["quality_report"]["rows"],
            "missing_rows": len(results["scanned"]["quality_report"]["missing_rows"]),
            "duplicate_rows": len(results["scanned"]["quality_report"]["duplicate_rows"]),
            "column_shift_errors": len(results["scanned"]["quality_report"]["column_shift_errors"]),
            "unicode_errors": results["scanned"]["unicode_errors"],
            "ocr_pages": len(results["scanned"]["quality_report"]["ocr_pages"]),
            "processing_time": results["scanned"]["processing_time"],
            "memory_usage": results["scanned"]["peak_memory_mb"]
        },
        "corrupted_font": {
            "rows_extracted": results["corrupted_font"]["quality_report"]["rows"],
            "missing_rows": len(results["corrupted_font"]["quality_report"]["missing_rows"]),
            "duplicate_rows": len(results["corrupted_font"]["quality_report"]["duplicate_rows"]),
            "column_shift_errors": len(results["corrupted_font"]["quality_report"]["column_shift_errors"]),
            "unicode_errors": results["corrupted_font"]["unicode_errors"],
            "ocr_pages": len(results["corrupted_font"]["quality_report"]["ocr_pages"]),
            "processing_time": results["corrupted_font"]["processing_time"],
            "memory_usage": results["corrupted_font"]["peak_memory_mb"]
        },
        "hindi": {
            "rows_extracted": results["hindi"]["quality_report"]["rows"],
            "missing_rows": len(results["hindi"]["quality_report"]["missing_rows"]),
            "duplicate_rows": len(results["hindi"]["quality_report"]["duplicate_rows"]),
            "column_shift_errors": len(results["hindi"]["quality_report"]["column_shift_errors"]),
            "unicode_errors": results["hindi"]["unicode_errors"],
            "ocr_pages": len(results["hindi"]["quality_report"]["ocr_pages"]),
            "processing_time": results["hindi"]["processing_time"],
            "memory_usage": results["hindi"]["peak_memory_mb"]
        },
        "gujarati": {
            "rows_extracted": results["gujarati"]["quality_report"]["rows"],
            "missing_rows": len(results["gujarati"]["quality_report"]["missing_rows"]),
            "duplicate_rows": len(results["gujarati"]["quality_report"]["duplicate_rows"]),
            "column_shift_errors": len(results["gujarati"]["quality_report"]["column_shift_errors"]),
            "unicode_errors": results["gujarati"]["unicode_errors"],
            "ocr_pages": len(results["gujarati"]["quality_report"]["ocr_pages"]),
            "processing_time": results["gujarati"]["processing_time"],
            "memory_usage": results["gujarati"]["peak_memory_mb"]
        }
    }
    
    report_path = "backend/tests/fixtures/production_audit_benchmark_results.json"
    with open(report_path, "w") as f:
        json.dump(master_report, f, indent=2)
        
    print(f"Production audit benchmarks completed. Report saved to: {report_path}")
    
    # Run controlled tests on the Hindi/Gujarati text to see if it's repaired
    print("\n--- Unicode Correction Verification ---")
    print("Hindi Original visual string contains: \\u093f\\u0915 (ि क)")
    print("Hindi Repaired text extract:")
    print("  ", repr(results["hindi"]["markdown"]))
    print("Gujarati Original visual string contains: \\u0abf\\u0a95 (િ ક)")
    print("Gujarati Repaired text extract:")
    print("  ", repr(results["gujarati"]["markdown"]))
    
    # Run validation checks on Large BOQ PDF specifically
    boq_rep = results["large_boq"]["quality_report"]
    print("\n--- Large BOQ PDF Validation Report ---")
    print(f"Rows extracted: {boq_rep['rows']}")
    print(f"Missing Row Errors found: {len(boq_rep['missing_rows'])}")
    for e in boq_rep["missing_rows"]:
        print(f"  - {e}")
    print(f"Duplicate Serial Errors found: {len(boq_rep['duplicate_rows'])}")
    for e in boq_rep["duplicate_rows"]:
        print(f"  - {e}")
    print(f"Calculation Errors found: {len(boq_rep['calculation_errors'])}")
    for e in boq_rep["calculation_errors"]:
        print(f"  - {e}")
    print(f"Column Shift / UOM Errors found: {len(boq_rep['column_shift_errors'])}")
    for e in boq_rep["column_shift_errors"]:
        print(f"  - {e}")

if __name__ == "__main__":
    run_all_audit_benchmarks()
