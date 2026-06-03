import re
from typing import List

# Matches contiguous lines starting and ending with |
table_regex = re.compile(r'((?:^[ \t]*\|[^\n]+\|[ \t]*$\n?)+)', re.MULTILINE)

def parse_markdown_table(table_str: str) -> dict:
    """
    Parses a single Markdown table string into headers and a list of data rows.
    """
    lines = [line.strip() for line in table_str.strip().split('\n') if line.strip()]
    if len(lines) < 2:
        return {"headers": [], "rows": [], "has_separator": False}
        
    # Split cells and filter leading/trailing empty splits
    def split_row(line):
        parts = line.split('|')
        # A markdown row like | cell1 | cell2 | splits to ['', ' cell1 ', ' cell2 ', '']
        if len(parts) >= 2 and parts[0] == '' and parts[-1] == '':
            return [p.strip() for p in parts[1:-1]]
        return [p.strip() for p in parts if p.strip()]

    headers = split_row(lines[0])
    
    # Check if second line is the separator (e.g. |---|---|)
    has_separator = False
    data_start_idx = 1
    if len(lines) > 1 and all(c in '|-: \t' for c in lines[1].replace('|', '')):
        has_separator = True
        data_start_idx = 2
        
    rows = []
    for line in lines[data_start_idx:]:
        rows.append(split_row(line))
        
    return {
        "headers": headers,
        "rows": rows,
        "has_separator": has_separator,
        "col_count": len(headers)
    }

def serialize_table_to_markdown(headers: List[str], rows: List[List[str]]) -> str:
    """
    Converts headers and rows back to a clean Markdown table.
    """
    if not headers:
        return ""
        
    col_widths = [len(h) for h in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            if idx < len(col_widths):
                col_widths[idx] = max(col_widths[idx], len(str(cell)))
                
    # Build header row
    header_line = "| " + " | ".join(h.ljust(col_widths[i]) for i, h in enumerate(headers)) + " |"
    # Build separator row
    separator_line = "|-" + "-|-".join("-" * col_widths[i] for i in range(len(headers))) + "-|"
    
    # Build data rows
    row_lines = []
    for row in rows:
        # Pad row to match header columns if it's shorter
        padded_row = list(row) + [""] * (len(headers) - len(row))
        padded_row = padded_row[:len(headers)] # truncate if longer
        row_str = "| " + " | ".join(str(cell).ljust(col_widths[i]) for i, cell in enumerate(padded_row)) + " |"
        row_lines.append(row_str)
        
    return "\n".join([header_line, separator_line] + row_lines)

def repair_broken_rows(headers: List[str], rows: List[List[str]]) -> List[List[str]]:
    """
    Scans table rows for multi-line cell fragmentation (common in BOQ descriptions).
    Merges rows that are fragments of the previous row (missing serial number and quantity/rates).
    """
    if len(rows) <= 1:
        return rows
        
    reconstructed_rows = []
    prev_row = None
    
    for row in rows:
        if not row:
            continue
            
        # Ensure row has matching columns
        padded_row = row + [""] * (len(headers) - len(row))
        padded_row = padded_row[:len(headers)]
        
        # Check if this row is a fragment:
        # - Serial number / index column is empty
        # - Numeric values like Quantity, Rate, Amount (usually towards the end) are empty
        is_fragment = False
        if prev_row is not None:
            serial_empty = not padded_row[0].strip()
            
            # Check if value columns are empty (if we have at least 4 columns)
            # Typically cols 2+ are Unit, Qty, Rate, Amount. Let's inspect them.
            values_empty = True
            for val_idx in range(2, len(padded_row)):
                cell_val = padded_row[val_idx].strip()
                # If there's a digit in what should be a blank line, it's probably a new row
                if cell_val and any(c.isdigit() for c in cell_val):
                    values_empty = False
                    break
            
            # If serial number is empty and numeric fields are empty, but description is not empty,
            # this is a wrapped description fragment.
            description_filled = len(padded_row) > 1 and padded_row[1].strip()
            if serial_empty and values_empty and description_filled:
                is_fragment = True
                
        if is_fragment:
            # Merge this fragment into the previous row
            for idx in range(len(headers)):
                cell_text = padded_row[idx].strip()
                if cell_text:
                    if prev_row[idx].strip():
                        # Append with space if both have text
                        prev_row[idx] = f"{prev_row[idx]} {cell_text}"
                    else:
                        prev_row[idx] = cell_text
        else:
            # Treat as a new row
            prev_row = list(padded_row)
            reconstructed_rows.append(prev_row)
            
    return reconstructed_rows

def headers_are_similar(h1: List[str], h2: List[str]) -> bool:
    """Checks if two header lists are similar (same column count and >= 70% match similarity)."""
    if len(h1) != len(h2):
        return False
    if not h1:
        return True
    match_count = 0
    for c1, c2 in zip(h1, h2):
        c1_clean = c1.lower().strip()
        c2_clean = c2.lower().strip()
        # Match if identical, or one is empty, or one is a substring of the other
        if c1_clean == c2_clean or not c1_clean or not c2_clean or c1_clean in c2_clean or c2_clean in c1_clean:
            match_count += 1
    return match_count / len(h1) >= 0.7

def merge_consecutive_tables(markdown_text: str) -> str:
    """
    Scans the document for tables and merges contiguous tables that represent
    the same multi-page table (matching column counts and header profiles).
    """
    # Find all table blocks in the document
    matches = list(table_regex.finditer(markdown_text))
    if not matches:
        return markdown_text
        
    repaired_doc = []
    last_pos = 0
    pending_table = None
    
    for match in matches:
        start, end = match.start(), match.end()
        # Add the text before the table
        repaired_doc.append(markdown_text[last_pos:start])
        
        current_table_str = match.group(1)
        parsed = parse_markdown_table(current_table_str)
        
        if not parsed["headers"]:
            # Not a valid table, preserve as-is
            repaired_doc.append(current_table_str)
            last_pos = end
            continue
            
        if pending_table is None:
            pending_table = parsed
        else:
            # Check if we can merge current table with pending table
            # Merge conditions: same column count, and either headers are similar
            # or current table headers match the first row, or it's a page-split table.
            headers_match = headers_are_similar(pending_table["headers"], parsed["headers"])
            cols_match = pending_table["col_count"] == parsed["col_count"]
            
            # Also check if intermediate text between tables is just blank lines/page breaks
            inter_text = markdown_text[last_pos:start].strip()
            is_clean_break = not inter_text or "page" in inter_text.lower() or inter_text.replace('\n', '') == ""
            
            if cols_match and (headers_match or is_clean_break):
                # Append rows of current table to pending table (skip header of the split table)
                pending_table["rows"].extend(parsed["rows"])
                # Wipe the intermediate text we appended (if it was just page break whitespace)
                if is_clean_break and repaired_doc:
                    repaired_doc[-1] = "" # remove the page break text
            else:
                # Can't merge, serialize pending table and start a new one
                repaired_doc.append(serialize_table_to_markdown(pending_table["headers"], pending_table["rows"]))
                # Keep any intermediate text that wasn't a clean break
                repaired_doc.append(markdown_text[last_pos:start])
                pending_table = parsed
                
        last_pos = end
        
    if pending_table:
        repaired_doc.append(serialize_table_to_markdown(pending_table["headers"], pending_table["rows"]))
        
    repaired_doc.append(markdown_text[last_pos:])
    return "".join(repaired_doc)

def reconstruct_markdown_tables(markdown_text: str) -> str:
    """
    Main entry point. Repairs broken rows inside tables, and merges multi-page splits.
    """
    # 1. First, merge consecutive tables
    merged_text = merge_consecutive_tables(markdown_text)
    
    # 2. Re-parse all tables and repair broken rows inside them
    final_doc = []
    last_pos = 0
    
    for match in table_regex.finditer(merged_text):
        start, end = match.start(), match.end()
        final_doc.append(merged_text[last_pos:start])
        
        table_str = match.group(1)
        parsed = parse_markdown_table(table_str)
        
        if parsed["headers"]:
            repaired_rows = repair_broken_rows(parsed["headers"], parsed["rows"])
            reconstructed_table = serialize_table_to_markdown(parsed["headers"], repaired_rows)
            final_doc.append(reconstructed_table)
        else:
            final_doc.append(table_str)
            
        last_pos = end
        
    final_doc.append(merged_text[last_pos:])
    return "".join(final_doc)
