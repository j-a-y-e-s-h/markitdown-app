import re
from typing import List
from table_reconstructor import table_regex, parse_markdown_table
from boq_validator import validate_boq_table

def generate_quality_report(
    markdown_text: str, 
    total_pages: int, 
    ocr_pages: List[int], 
    unicode_score_raw: float
) -> dict:
    """
    Scans the converted Markdown document, parses all tables, aggregates
    validation checks, and computes individual quality metrics and scores.
    """
    all_missing = []
    all_duplicates = []
    all_column_shifts = []
    all_calculations = []
    total_rows = 0
    
    # Locate and validate all tables in the markdown text
    matches = list(table_regex.finditer(markdown_text))
    
    for match in matches:
        table_str = match.group(1)
        parsed = parse_markdown_table(table_str)
        
        if parsed["headers"]:
            rows = parsed["rows"]
            total_rows += len(rows)
            
            # Run BOQ validator rules on this table
            results = validate_boq_table(parsed["headers"], rows)
            
            all_missing.extend(results["missing_rows"])
            all_duplicates.extend(results["duplicate_rows"])
            all_column_shifts.extend(results["column_shift_errors"])
            all_calculations.extend(results["calculation_errors"])
            
    # Calculate scores (out of 100)
    # 1. Unicode Score (from character health check)
    unicode_score = int(unicode_score_raw * 100)
    unicode_score = max(0, min(100, unicode_score))
    
    # 2. Table Score: penalize based on column shift errors
    # 0 errors = 100 score, each error reduces it by 5 points
    table_score = 100 - (len(all_column_shifts) * 5)
    table_score = max(0, min(100, table_score))
    
    # 3. BOQ Score: penalize based on missing rows, duplicates, and calculations
    boq_penalties = (len(all_missing) * 5) + (len(all_duplicates) * 5) + (len(all_calculations) * 5)
    boq_score = 100 - boq_penalties
    boq_score = max(0, min(100, boq_score))
    
    # 4. Overall Score: Weighted average
    # 30% Unicode, 30% Table structure, 40% BOQ details
    overall_score = round(unicode_score * 0.3 + table_score * 0.3 + boq_score * 0.4)
    overall_score = max(0, min(100, overall_score))
    
    return {
        "pages": total_pages,
        "rows": total_rows,
        "missing_rows": all_missing,
        "duplicate_rows": all_duplicates,
        "column_shift_errors": all_column_shifts,
        "calculation_errors": all_calculations,
        "ocr_pages": sorted(list(set(ocr_pages))),
        "unicode_score": unicode_score,
        "table_score": table_score,
        "boq_score": boq_score,
        "overall_score": overall_score
    }
