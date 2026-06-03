import os
import fitz
import pdfplumber
from typing import List, Tuple
from unicode_handler import repair_indic_text, calculate_unicode_quality_score
from corruption_detector import detect_page_corruption
from ocr_engine import convert_pdf_page_to_image, get_ocr_provider
from table_reconstructor import serialize_table_to_markdown, reconstruct_markdown_tables
from validation_engine import generate_quality_report

def process_pdf_document(
    pdf_path: str,
    llm_enabled: bool = False,
    openai_api_key: str = None,
    openai_model: str = "gpt-4o"
) -> Tuple[str, dict]:
    """
    Orchestrates the advanced PDF extraction pipeline:
    - Page-by-page PyMuPDF extraction
    - Table-heavy page routing to pdfplumber
    - Indic text matra/ligature reordering
    - Text corruption scoring and pluggable OpenAI OCR fallback
    - Global table reconstruction and validation reporting
    """
    doc = None
    pdf_plumber_doc = None
    ocr_pages = []
    reconstructed_pages = []

    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        raise RuntimeError(f"Failed to open PDF with PyMuPDF: {e}") from e

    try:
        pdf_plumber_doc = pdfplumber.open(pdf_path)
    except Exception as e:
        raise RuntimeError(f"Failed to open PDF with pdfplumber: {e}") from e

    total_pages = len(doc)
    
    try:
        for page_num in range(total_pages):
            page = doc.load_page(page_num)
            
            # Step 1: Extract graphics metadata to check if page is scanned
            has_graphics = len(page.get_images()) > 0 or len(page.get_drawings()) > 0
            
            # Check if page has tables using PyMuPDF's fast C-level table locator
            tables_found = page.find_tables()
            has_tables = len(tables_found.tables) > 0
            
            # Step 2: Perform digital text extraction using PyMuPDF
            digital_text = page.get_text("text")
            digital_text_repaired = repair_indic_text(digital_text)
            
            # Step 3: Run corruption checks
            corruption_stats = detect_page_corruption(digital_text_repaired, page_num + 1, has_graphics)
            
            page_markdown = ""
            
            # Step 4: Routing decision
            if corruption_stats["requires_ocr"] and llm_enabled and openai_api_key:
                # Page is corrupted/scanned -> trigger OCR fallback
                try:
                    image_bytes = convert_pdf_page_to_image(pdf_path, page_num)
                    ocr_provider = get_ocr_provider("openai", api_key=openai_api_key, model=openai_model)
                    
                    # Run high-fidelity Vision OCR
                    page_markdown = ocr_provider.extract(image_bytes)
                    ocr_pages.append(page_num + 1)
                except Exception as e:
                    # If OCR fails, fall back to digital text with matra repair
                    page_markdown = digital_text_repaired + f"\n\n<!-- OCR Failed for page {page_num+1}: {str(e)} -->"
            elif has_tables:
                # Page is digitally readable and has tables -> extract tables with pdfplumber
                plumb_page = pdf_plumber_doc.pages[page_num]
                tables = plumb_page.extract_tables()
                    
                if tables:
                    # Tabular page: Extract tables & wrap them in markdown
                    markdown_tables = []
                    for table in tables:
                        if not table or not table[0]:
                            continue
                        # Use first row as headers, handle None values
                        headers = [str(c or "").strip() for c in table[0]]
                        rows = [[str(c or "").strip() for c in r] for r in table[1:]]
                        
                        # Generate clean markdown table
                        markdown_table = serialize_table_to_markdown(headers, rows)
                        markdown_tables.append(markdown_table)
                        
                    # Extract surrounding text blocks outside the table bboxes using PyMuPDF
                    non_table_paragraphs = []
                    table_bboxes = [t.bbox for t in tables_found.tables]
                    
                    for block in page.get_text("blocks"):
                        bx0, by0, bx1, by1, btext, block_no, block_type = block
                        inside_table = False
                        for tx0, ty0, tx1, ty1 in table_bboxes:
                            # Calculate intersection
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
                            # Apply Indic text repair and strip
                            repaired_block_text = repair_indic_text(btext.strip())
                            if repaired_block_text:
                                non_table_paragraphs.append(repaired_block_text)
                                
                    clean_paragraphs = "\n".join(non_table_paragraphs)
                    page_markdown = clean_paragraphs + "\n\n" + "\n\n".join(markdown_tables)
                else:
                    page_markdown = digital_text_repaired
            else:
                # Plain text page: use PyMuPDF extraction directly (C-level performance)
                page_markdown = digital_text_repaired
            
            reconstructed_pages.append(page_markdown)
            
    finally:
        if doc is not None:
            try:
                doc.close()
            except Exception:
                pass
        if pdf_plumber_doc is not None:
            try:
                pdf_plumber_doc.close()
            except Exception:
                pass
        
    # Join all pages with standard Markdown page breaks
    raw_markdown = "\n\n---\n\n".join(reconstructed_pages)
    
    # Step 5: Global table reconstruction (merge split tables, repair fragmented description cells)
    final_markdown = reconstruct_markdown_tables(raw_markdown)
    
    # Step 6: Global Unicode Quality check
    global_unicode_score = calculate_unicode_quality_score(final_markdown)
    
    # Step 7: Run BOQ Validator & validation engine
    quality_report = generate_quality_report(
        final_markdown,
        total_pages,
        ocr_pages,
        global_unicode_score
    )
    
    return final_markdown, quality_report
