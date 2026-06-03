import re
from typing import List, Tuple

# Common standard BOQ units
VALID_BOQ_UNITS = {
    'cum', 'sqm', 'mt', 'kg', 'nos', 'rft', 'bags', 'each', 'no', 'number', 'numbers',
    'sqft', 'cft', 'rm', 'running meter', 'tonne', 'ton', 'lumpsum', 'ls', 'job', 'set',
    'sq.m', 'cu.m', 'r.m', 'km', 'meter', 'm', 'per', 'qt', 'quintal'
}

def clean_numeric_value(val_str: str) -> float:
    """Removes currency symbols, commas, and whitespace, converting string to float."""
    if not val_str:
        return 0.0
    cleaned = re.sub(r'[^\d.-]', '', val_str)
    try:
        return float(cleaned)
    except ValueError:
        return 0.0

def find_boq_column_mappings(headers: List[str]) -> dict:
    """
    Identifies column indexes for Serial Number, Description, Unit, Qty, Rate, and Amount.
    """
    mappings = {
        "serial": 0,       # Default first column
        "description": 1,  # Default second column
        "unit": -1,
        "qty": -1,
        "rate": -1,
        "amount": -1
    }
    
    for idx, h in enumerate(headers):
        h_lower = h.lower().strip()
        if any(w in h_lower for w in ['sl.no', 'sl no', 's.no', 's no', 'item no', 'serial']):
            mappings["serial"] = idx
        elif any(w in h_lower for w in ['description', 'particulars', 'item description']):
            mappings["description"] = idx
        elif any(w in h_lower for w in ['unit', 'uom']):
            mappings["unit"] = idx
        elif any(w in h_lower for w in ['qty', 'quantity']):
            mappings["qty"] = idx
        elif any(w in h_lower for w in ['rate', 'unit price', 'unit rate']):
            mappings["rate"] = idx
        elif any(w in h_lower for w in ['amount', 'total', 'value', 'total amount']):
            # Prioritize total amount over general rate
            mappings["amount"] = idx
            
    return mappings

def detect_missing_serial_numbers(rows: List[List[str]], serial_idx: int) -> List[str]:
    """
    Analyzes the serial numbers column to find gaps in sequence (e.g. skipping from 3 to 5).
    Handles both integers and simple decimals (e.g., 1.01, 1.02).
    """
    errors = []
    seen_integers = []
    
    for row_idx, row in enumerate(rows):
        if serial_idx >= len(row):
            continue
        val = row[serial_idx].strip()
        
        # Extract the first integer if it's a numeric sequence (e.g., "1", "1.1" -> 1)
        match = re.match(r'^(\d+)', val)
        if match:
            num = int(match.group(1))
            seen_integers.append((num, val, row_idx))
            
    if len(seen_integers) > 1:
        # Check integer sequence continuity
        # e.g., if num skips
        prev_num = None
        for current_num, val, r_idx in seen_integers:
            if prev_num is not None:
                diff = current_num - prev_num
                if diff > 1:
                    # Gap detected
                    for missing in range(prev_num + 1, current_num):
                        errors.append(f"Row {r_idx + 1}: Missing Serial Number {missing} (Gap between {prev_num} and {current_num})")
            prev_num = current_num
            
    return errors

def detect_duplicate_serial_numbers(rows: List[List[str]], serial_idx: int) -> List[str]:
    """Finds rows that repeat the exact same non-empty serial number."""
    errors = []
    seen_serials = {} # serial -> list of row indices
    
    for row_idx, row in enumerate(rows):
        if serial_idx >= len(row):
            continue
        val = row[serial_idx].strip()
        
        # Only check if serial is populated and has some letters/numbers
        if val and re.search(r'[a-zA-Z0-9]', val):
            if val in seen_serials:
                seen_serials[val].append(row_idx + 1)
            else:
                seen_serials[val] = [row_idx + 1]
                
    for serial, instances in seen_serials.items():
        if len(instances) > 1:
            errors.append(f"Duplicate Serial Number '{serial}' found on rows: {', '.join(map(str, instances))}")
            
    return errors

def detect_column_drift(rows: List[List[str]], mappings: dict) -> List[str]:
    """
    Identifies rows where text cells drift into numeric fields,
    which represents parser column boundary shift errors.
    """
    errors = []
    qty_idx = mappings["qty"]
    rate_idx = mappings["rate"]
    amount_idx = mappings["amount"]
    
    for row_idx, row in enumerate(rows):
        # Inspect columns that should be strictly numeric
        for col_name, idx in [("Quantity", qty_idx), ("Rate", rate_idx), ("Amount", amount_idx)]:
            if idx >= 0 and idx < len(row):
                cell_val = row[idx].strip()
                if cell_val:
                    # If it contains alphabetical characters (not just symbols, spaces, numbers, decimals)
                    # E.g. "Ten cum" in quantity column indicates column drift
                    if re.search(r'[a-zA-Z]{3,}', cell_val):
                        errors.append(f"Row {row_idx + 1}: Potential Column Drift. Text found in numeric '{col_name}' column: '{cell_val}'")
                        
    return errors

def detect_amount_mismatch(rows: List[List[str]], mappings: dict) -> List[str]:
    """
    Validates arithmetic consistency: Qty * Rate = Amount.
    Returns mismatch reports.
    """
    errors = []
    qty_idx = mappings["qty"]
    rate_idx = mappings["rate"]
    amount_idx = mappings["amount"]
    
    # Mismatches can only be verified if Qty, Rate, and Amount columns are mapped
    if qty_idx < 0 or rate_idx < 0 or amount_idx < 0:
        return errors
        
    for row_idx, row in enumerate(rows):
        max_idx = max(qty_idx, rate_idx, amount_idx)
        if len(row) <= max_idx:
            continue
            
        qty_str = row[qty_idx].strip()
        rate_str = row[rate_idx].strip()
        amount_str = row[amount_idx].strip()
        
        if qty_str and rate_str:
            qty = clean_numeric_value(qty_str)
            rate = clean_numeric_value(rate_str)
            amount = clean_numeric_value(amount_str) if amount_str else 0.0
            
            if qty > 0 and rate > 0:
                expected_amount = round(qty * rate, 2)
                # Allow minor float discrepancy (e.g. 2 rupees/dollars rounding)
                if abs(expected_amount - amount) > 2.0:
                    errors.append(
                        f"Row {row_idx + 1}: Calculation Error. "
                        f"Qty ({qty_str}) * Rate ({rate_str}) = expected {expected_amount}, "
                        f"but found Amount ({amount_str or '0.0'})"
                    )
                    
    return errors

def detect_invalid_units(rows: List[List[str]], unit_idx: int) -> List[str]:
    """
    Checks if values in UOM column are standard construction units.
    Reports gibberish units caused by parser misalignment.
    """
    errors = []
    if unit_idx < 0:
        return errors
        
    for row_idx, row in enumerate(rows):
        if len(row) <= unit_idx:
            continue
        unit_val = row[unit_idx].strip()
        
        # Clean unit string for checking
        clean_unit = re.sub(r'[^\w\s./]', '', unit_val).lower().strip()
        
        # Report if field has text but is not in our known list of UOMs
        # Ignore numeric values (since sometimes columns get shifted)
        if clean_unit and not any(c.isdigit() for c in clean_unit):
            if clean_unit not in VALID_BOQ_UNITS and len(clean_unit) > 1:
                # Limit length check to ignore full sentences that might be header drifts
                if len(clean_unit) < 15:
                    errors.append(f"Row {row_idx + 1}: Unrecognized Unit of Measure (UOM): '{unit_val}'")
                    
    return errors

def validate_boq_table(headers: List[str], rows: List[List[str]]) -> dict:
    """
    Runs all BOQ diagnostics on a single parsed table.
    """
    mappings = find_boq_column_mappings(headers)
    
    missing_serials = detect_missing_serial_numbers(rows, mappings["serial"])
    duplicate_serials = detect_duplicate_serial_numbers(rows, mappings["serial"])
    column_drifts = detect_column_drift(rows, mappings)
    math_errors = detect_amount_mismatch(rows, mappings)
    invalid_units = detect_invalid_units(rows, mappings["unit"])
    
    return {
        "missing_rows": missing_serials,
        "duplicate_rows": duplicate_serials,
        "column_shift_errors": column_drifts + invalid_units,
        "calculation_errors": math_errors
    }
