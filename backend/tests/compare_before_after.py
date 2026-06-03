"""
Verification of Extraction Output Identity:
Compares the extraction output using the current refactored code (pdfplumber opened once)
against the previous code (pdfplumber opened per-page).
"""
import sys
import os
import hashlib
import difflib
from typing import Tuple

# Setup import path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))

import fitz
import pdfplumber
from unicode_handler import repair_indic_text, calculate_unicode_quality_score
from corruption_detector import detect_page_corruption
from ocr_engine import convert_pdf_page_to_image, get_ocr_provider
from table_reconstructor import serialize_table_to_markdown, reconstruct_markdown_tables
from validation_engine import generate_quality_report

# Recreate the exact "BEFORE" pipeline function
def process_pdf_document_before(
    pdf_path: str,
    llm_enabled: bool = False,
    openai_api_key: str = None,
    openai_model: str = "gpt-4o"
) -> Tuple[str, dict]:
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    
    ocr_pages = []
    reconstructed_pages = []
    
    try:
        for page_num in range(total_pages):
            page = doc.load_page(page_num)
            has_graphics = len(page.get_images()) > 0 or len(page.get_drawings()) > 0
            tables_found = page.find_tables()
            has_tables = len(tables_found.tables) > 0
            
            digital_text = page.get_text("text")
            digital_text_repaired = repair_indic_text(digital_text)
            
            corruption_stats = detect_page_corruption(digital_text_repaired, page_num + 1, has_graphics)
            page_markdown = ""
            
            if corruption_stats["requires_ocr"] and llm_enabled and openai_api_key:
                try:
                    image_bytes = convert_pdf_page_to_image(pdf_path, page_num)
                    ocr_provider = get_ocr_provider("openai", api_key=openai_api_key, model=openai_model)
                    page_markdown = ocr_provider.extract(image_bytes)
                    ocr_pages.append(page_num + 1)
                except Exception as e:
                    page_markdown = digital_text_repaired + f"\n\n<!-- OCR Failed for page {page_num+1}: {str(e)} -->"
            elif has_tables:
                # BEFORE FIX: Opened pdfplumber once per page
                with pdfplumber.open(pdf_path) as plumb_doc:
                    plumb_page = plumb_doc.pages[page_num]
                    tables = plumb_page.extract_tables()
                    
                if tables:
                    markdown_tables = []
                    for table in tables:
                        if not table or not table[0]:
                            continue
                        headers = [str(c or "").strip() for c in table[0]]
                        rows = [[str(c or "").strip() for c in r] for r in table[1:]]
                        markdown_table = serialize_table_to_markdown(headers, rows)
                        markdown_tables.append(markdown_table)
                        
                    non_table_paragraphs = []
                    table_bboxes = [t.bbox for t in tables_found.tables]
                    
                    for block in page.get_text("blocks"):
                        bx0, by0, bx1, by1, btext, block_no, block_type = block
                        inside_table = False
                        for tx0, ty0, tx1, ty1 in table_bboxes:
                            ox0 = max(bx0, tx0)
                            oy0 = max(by0, ty0)
                            ox1 = min(bx1, tx1)
                            oy1 = min(by1, ty1)
                            if ox1 > ox0 and oy1 > oy0:
                                intersect_area = (ox1 - ox0) * (oy1 - oy0)
                                block_area = (bx1 - bx0) * (by1 - by0)
                                if block_area > 0 and (intersect_area / block_area) > 0.5:
                                    inside_table = True
                                    break
                        if not inside_table:
                            repaired_block_text = repair_indic_text(btext.strip())
                            if repaired_block_text:
                                non_table_paragraphs.append(repaired_block_text)
                                
                    clean_paragraphs = "\n".join(non_table_paragraphs)
                    page_markdown = clean_paragraphs + "\n\n" + "\n\n".join(markdown_tables)
                else:
                    page_markdown = digital_text_repaired
            else:
                page_markdown = digital_text_repaired
            
            reconstructed_pages.append(page_markdown)
            
    finally:
        doc.close()
        
    raw_markdown = "\n\n---\n\n".join(reconstructed_pages)
    final_markdown = reconstruct_markdown_tables(raw_markdown)
    global_unicode_score = calculate_unicode_quality_score(final_markdown)
    quality_report = generate_quality_report(
        final_markdown,
        total_pages,
        ocr_pages,
        global_unicode_score
    )
    return final_markdown, quality_report

# Import the AFTER pipeline
from pipeline import process_pdf_document as process_pdf_document_after

PDFS = {
    "MarkItDown_Test_BOQ.pdf": r"C:\Users\Admin\Downloads\MarkItDown_Test_BOQ.pdf",
    "Government_Tender_BOQ_Stress_Test_60_Pages.pdf": r"C:\Users\Admin\Downloads\Government_Tender_BOQ_Stress_Test_60_Pages.pdf",
    "Agreement - MC_2026_0002 (1).pdf": r"C:\Users\Admin\Desktop\BackUp\[C+]\Users\jke36\Downloads\Agreement - MC_2026_0002 (1).pdf",
}

for name, path in PDFS.items():
    print(f"Comparing before/after outputs for {name}...")
    if not os.path.exists(path):
        print(f"  [ERROR] File not found at: {path}")
        continue

    # Extract with BEFORE
    md_before, rep_before = process_pdf_document_before(path)

    # Extract with AFTER
    md_after, rep_after = process_pdf_document_after(path)

    # Calculate checksums
    hash_before = hashlib.md5(md_before.encode("utf-8")).hexdigest()
    hash_after = hashlib.md5(md_after.encode("utf-8")).hexdigest()

    if hash_before == hash_after:
        print(f"  [PASS] Extraction output is identical (MD5: {hash_after})")
    else:
        print(f"  [FAIL] Outputs differ! MD5 Before: {hash_before}, MD5 After: {hash_after}")
        # Print a unified diff of the first few differing lines
        diff = list(difflib.unified_diff(
            md_before.splitlines(keepends=True),
            md_after.splitlines(keepends=True),
            fromfile='Before (pdfplumber open per-page)',
            tofile='After (pdfplumber open once)',
            n=3
        ))
        print("".join(diff[:20]))

    if rep_before == rep_after:
        print("  [PASS] Quality reports are identical")
    else:
        print("  [FAIL] Quality reports differ:")
        print("    Before:", rep_before)
        print("    After :", rep_after)
    print("-" * 60)
