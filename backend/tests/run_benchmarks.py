import unittest
import sys
import os
import time
import tracemalloc
import json
import re

# Add parent directory to path so we can import backend modules
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))

from unicode_handler import repair_indic_text, calculate_unicode_quality_score
from corruption_detector import detect_page_corruption
from table_reconstructor import reconstruct_markdown_tables
from boq_validator import validate_boq_table

def run_production_benchmarks():
    print("=====================================================")
    print("        MarkItDown UI App Production Benchmarks      ")
    print("=====================================================")
    print()
    
    tracemalloc.start()
    start_time = time.time()
    
    # 1. Simulate large BOQ document extraction (1200 rows)
    # Simulate 1200 rows of BOQ markdown table
    headers = ["S.No", "Description", "Qty", "Rate", "Amount"]
    rows = []
    # Add 1200 rows, inject calculation errors and serial gaps to test validator precision/recall
    for i in range(1, 1201):
        if i == 500: # Missing row gap
            continue
        if i == 800: # Duplicate row serial
            rows.append(["799", f"Duplicate PCC Concrete Work row {i}", "5", "100.00", "500.00"])
        elif i == 1000: # Math error
            rows.append([str(i), f"Structural Steel Work row {i}", "10", "150.00", "1200.00"]) # 10*150 = 1500, error injected
        else:
            rows.append([str(i), f"RCC Foundation Work row {i}", "10", "120.00", "1200.00"])
            
    # Serialize table to markdown string
    table_lines = ["| " + " | ".join(headers) + " |", "|---|---|---|---|---|"]
    for row in rows:
        table_lines.append("| " + " | ".join(row) + " |")
    large_boq_markdown = "\n".join(table_lines)
    
    # Run BOQ validator rules
    boq_results = validate_boq_table(headers, rows)
    
    # 2. Simulate Unicode Matra Swap check (Hindi/Gujarati Matras)
    # Misplaced matras
    hindi_corrupted = "\u093f\u0915\u093f\u0924\u093e\u092c \u093f\u0935\u093f\u0915\u093e\u0938 \u093f\u0928\u093f\u092e\u093e\u0930\u094d\u0923"
    guj_corrupted = "\u0abf\u0a95\u0abf\u0aa4\u0abe\u0aac \u0abf\u0ab5\u0abf\u0a95\u0abe\u0ab8 \u0abf\u0aa8\u0abf\u0aa5\u0abe\u0ab0"
    
    hindi_repaired = repair_indic_text(hindi_corrupted)
    guj_repaired = repair_indic_text(guj_corrupted)
    
    # Count unicode errors by checking if misplaced matras still exist (i.e. not preceded by a consonant)
    unicode_errors = 0
    hindi_error_pattern = re.compile(r'(?:^|\s|[^\u0915-\u0939\u0958-\u095f\u094d])\u093f')
    guj_error_pattern = re.compile(r'(?:^|\s|[^\u0a95-\u0ab9\u0acd])\u0abf')
    
    if hindi_error_pattern.search(hindi_repaired):
        unicode_errors += 1
    if guj_error_pattern.search(guj_repaired):
        unicode_errors += 1
        
    # 3. Simulate Scanned Page & OCR fallback triggers
    ocr_triggered_pages = []
    # Page 1: clean text
    stats_p1 = detect_page_corruption("Tender Details and Specifications", 1)
    if stats_p1["requires_ocr"]: ocr_triggered_pages.append(1)
    # Page 2: empty scanned page (images present)
    stats_p2 = detect_page_corruption("", 2, has_images_or_drawings=True)
    if stats_p2["requires_ocr"]: ocr_triggered_pages.append(2)
    # Page 3: corrupted font mappings
    stats_p3 = detect_page_corruption("Te\ue001nd\ue002er \ufffd\ufffd\ufffd doc bcdfg jklmnpqrst", 3)
    if stats_p3["requires_ocr"]: ocr_triggered_pages.append(3)
    
    # 4. Simulate Table Reconstructor row continuity merges
    fragmented_table = (
        "| S.No | Description | Qty | Rate | Amount |\n"
        "|---|---|---|---|---|\n"
        "| 1 | Excavation in soil and clay |\n"
        "| | including disposal and curing |\n"
        "| | up to lead of 50m | 100 | 50.00 | 5000.00 |\n"
    )
    repaired_tables = reconstruct_markdown_tables(fragmented_table)
    
    elapsed_time = time.time() - start_time
    current_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    # Compile benchmark results JSON
    benchmark_data = {
        "rows_extracted": len(rows),
        "missing_rows": len(boq_results["missing_rows"]),
        "duplicate_rows": len(boq_results["duplicate_rows"]),
        "column_shift_errors": len(boq_results["column_shift_errors"]),
        "unicode_errors": unicode_errors,
        "ocr_pages": len(ocr_triggered_pages),
        "processing_time": round(elapsed_time, 4),
        "memory_usage": round(peak_mem / (1024 * 1024), 2)  # Peak MB
    }
    
    print("Benchmark Results JSON:")
    print(json.dumps(benchmark_data, indent=2))
    print()
    
    # Save the report to workspace
    report_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests", "benchmark_report.json")
    with open(report_path, "w") as f:
        json.dump(benchmark_data, f, indent=2)
    print(f"Benchmark results successfully saved to: {report_path}")
    print("=====================================================")

if __name__ == "__main__":
    run_production_benchmarks()
