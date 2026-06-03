import fitz
import os

def create_system_font_fallback():
    # Standard Windows fonts that support Unicode / Indic scripts
    paths = [
        "C:\\Windows\\Fonts\\segoeui.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\times.ttf"
    ]
    for p in paths:
        if os.path.exists(p):
            return p
    return None

def generate_hindi_pdf(filename: str):
    doc = fitz.open()
    page = doc.new_page()
    font_path = "backend/tests/fonts/NotoSansDevanagari-Regular.ttf"
    
    # Register font if found
    font_name = "devfont" if os.path.exists(font_path) else "helv"
    
    # Write some standard Hindi text and some misplaced matra text
    # Standard: निविदा आमंत्रण सूचना (Notice Inviting Tender)
    # Correct logical representation: \u0928\u093f\u0935\u093f\u0926\u093e
    # Misplaced representation (visual): \u093f\u0928\u093f\u0935\u0926\u093e (where 'ि' is written before 'न')
    text_lines = [
        "Tender Document - Government of India",
        "विभाग: लोक निर्माण विभाग (PWD)",
        "विषय: सड़क निर्माण एवं सुदृढ़ीकरण कार्य",
        "निविदा संदर्भ: PWD/2026/HINDI/09",
        "1. निविदा आमंत्रण सूचना (NIT)",
        "2. कार्य का विवरण: मुख्य मार्ग का चौड़ीकरण।",
        "3. बजट: रु 50,00,000/-",
        "",
        "Misplaced matra text for testing unicode_handler:",
        "किताब -> \u093f\u0915\u0924\u093e\u092c",
        "विकास -> \u093f\u0935\u0915\u093e\u0938",
        "निर्माण -> \u093f\u0928\u093f\u092e\u093e\u0930\u094d\u0923"
    ]
    
    y = 50
    for line in text_lines:
        if os.path.exists(font_path):
            page.insert_text((50, y), line, fontname=font_name, fontfile=font_path, fontsize=12)
        else:
            page.insert_text((50, y), line, fontname="helv", fontsize=12)
        y += 25
        
    doc.save(filename)
    doc.close()
    print(f"Generated Hindi PDF: {filename}")

def generate_gujarati_pdf(filename: str):
    doc = fitz.open()
    page = doc.new_page()
    font_path = "backend/tests/fonts/NotoSansGujarati-Regular.ttf"
    font_name = "gujfont" if os.path.exists(font_path) else "helv"
    
    text_lines = [
        "Tender Document - Government of Gujarat",
        "માહિતી અને પ્રસારણ વિભાગ",
        "કામગીરી: નર્મદા કેનાલ સફાઈ અને સમારકામ",
        "સંદર્ભ ક્રમાંક: GWSSB/Guj/2026/12",
        "૧. કોન્ટ્રાક્ટ લાયકાત અને શરતો",
        "૨. અંદાજિત કિંમત: રૂ. ૨૫,૦૦,૦૦૦/-",
        "",
        "Misplaced Gujarati matra text for testing:",
        "કિતાબ -> \u0abf\u0a95\u0aa4\u0abe\u0aac",
        "વિકાસ -> \u0abf\u0ab5\u0abf\u0a95\u0abe\u0ab8",
        "નિર્માણ -> \u0abf\u0aa8\u0abf\u0aa5\u0abe\u0ab0"
    ]
    
    y = 50
    for line in text_lines:
        if os.path.exists(font_path):
            page.insert_text((50, y), line, fontname=font_name, fontfile=font_path, fontsize=12)
        else:
            page.insert_text((50, y), line, fontname="helv", fontsize=12)
        y += 25
        
    doc.save(filename)
    doc.close()
    print(f"Generated Gujarati PDF: {filename}")

def generate_corrupted_font_pdf(filename: str):
    doc = fitz.open()
    page = doc.new_page()
    
    # We write characters in the Private Use Area (PUA) range U+E000 to U+F8FF
    # to simulate a PDF with broken font encodings where copy-pasted text returns garbage.
    text_lines = [
        "Tender details for Project \ue001\ue002\ue003\ue004",
        "Item 1: \ue010\ue011\ue012\ue013 \ufffd\ufffd\ufffd",
        "Item 2: \uf001\uf002\uf003\uf004 (Plane 15 PUA)",
        "Standard Text here to see if corruption score registers correctly.",
        "Gibberish words: bcdfg jklmnpqrst xzwyq."
    ]
    
    y = 50
    for line in text_lines:
        page.insert_text((50, y), line, fontname="helv", fontsize=12)
        y += 25
        
    doc.save(filename)
    doc.close()
    print(f"Generated Corrupted Font PDF: {filename}")

def generate_scanned_pdf(filename: str):
    # To create a scanned PDF:
    # 1. Create a temporary PDF with text
    # 2. Render that PDF to an image
    # 3. Create a new PDF and insert the image
    # This results in a PDF containing only images of text (scanned PDF)
    temp_pdf = "temp_scanned_source.pdf"
    doc_temp = fitz.open()
    page_temp = doc_temp.new_page()
    
    text_lines = [
        "SCANNED DOCUMENT",
        "This page contains no digital text.",
        "It was scanned using a flatbed scanner.",
        "Tender No: PWD-EAST-8827-2026",
        "Project: Construction of flyover at Ring Road.",
        "Total Estimated Cost: USD 1.2 Million",
        "Completion Period: 12 Months"
    ]
    y = 100
    for line in text_lines:
        page_temp.insert_text((100, y), line, fontname="helv", fontsize=14)
        y += 35
        
    doc_temp.save(temp_pdf)
    doc_temp.close()
    
    # Render to image
    doc_read = fitz.open(temp_pdf)
    page_read = doc_read.load_page(0)
    pix = page_read.get_pixmap(dpi=150)
    image_path = "temp_page.png"
    pix.save(image_path)
    doc_read.close()
    
    # Create scanned PDF
    doc_scanned = fitz.open()
    page_scanned = doc_scanned.new_page()
    # Insert the image covering the full page
    rect = page_scanned.rect
    page_scanned.insert_image(rect, filename=image_path)
    doc_scanned.save(filename)
    doc_scanned.close()
    
    # Cleanup temp files
    if os.path.exists(temp_pdf): os.remove(temp_pdf)
    if os.path.exists(image_path): os.remove(image_path)
    print(f"Generated Scanned PDF: {filename}")

def draw_pdf_table(page, start_x, start_y, col_widths, row_height, headers, rows):
    # Draw table border and grid lines
    shape = page.new_shape()
    
    num_cols = len(col_widths)
    num_rows = len(rows) + 1 # +1 for headers
    
    table_width = sum(col_widths)
    table_height = num_rows * row_height
    
    # Draw horizontal lines
    for i in range(num_rows + 1):
        y = start_y + i * row_height
        shape.draw_line((start_x, y), (start_x + table_width, y))
        
    # Draw vertical lines
    x = start_x
    shape.draw_line((x, start_y), (x, start_y + table_height))
    for w in col_widths:
        x += w
        shape.draw_line((x, start_y), (x, start_y + table_height))
        
    shape.finish(color=(0, 0, 0), width=1)
    shape.commit()
    
    # Insert text for headers
    x = start_x
    for idx, h in enumerate(headers):
        page.insert_text((x + 5, start_y + row_height - 5), str(h), fontname="hebo", fontsize=10)
        x += col_widths[idx]
        
    # Insert text for rows
    for r_idx, row in enumerate(rows):
        y = start_y + (r_idx + 1) * row_height
        x = start_x
        for c_idx, cell in enumerate(row):
            if c_idx < len(col_widths):
                page.insert_text((x + 5, y + row_height - 5), str(cell), fontname="helv", fontsize=9)
                x += col_widths[c_idx]

def generate_large_boq_pdf(filename: str):
    doc = fitz.open()
    
    # We will create a landscape multi-page BOQ document
    # A4 landscape is 842 x 595
    # Page 1: Title and start of table
    page1 = doc.new_page(width=842, height=595)
    page1.insert_text((50, 40), "BILL OF QUANTITIES (BOQ)", fontname="hebo", fontsize=16)
    page1.insert_text((50, 60), "Tender No: NHAI/HQ/2026/EPC-04", fontname="helv", fontsize=11)
    page1.insert_text((50, 75), "Project: Widening and Strengthening of National Highway 44 (NH-44)", fontname="helv", fontsize=11)
    
    headers = ["S.No", "Description", "Qty", "Rate", "Amount"]
    col_widths = [50, 350, 80, 100, 120]
    row_height = 25
    
    # Table rows for page 1
    # We will inject some split rows (fragmented description cells)
    # Row 1: Normal
    # Row 2: Fragmented description (wrapped across lines)
    # Row 3: Normal
    # Row 4: Duplicate serial number (repeats 3)
    # Row 5: Calculation error
    # Row 6: Normal
    rows_p1 = [
        ["1", "Excavation in all classes of soil for foundation including shoring and bailing out water.", "120.00", "250.00", "30000.00"],
        ["2", "Providing and laying cement concrete 1:3:6 (1 cement : 3 coarse sand : 6 graded stone aggregate)", "", "", ""],
        ["", "of 20mm nominal size) in foundation and plinth.", "45.00", "4200.00", "189000.00"], # split row
        ["3", "Providing and laying reinforced cement concrete (RCC) M-25 grade excluding reinforcement.", "85.00", "6500.00", "552500.00"],
        ["3", "Duplicate RCC M-25 row (Simulating duplicate error)", "10.00", "6500.00", "65000.00"], # Duplicate serial
        ["4", "Supplying, fitting and placing HYSD bar reinforcement including bending and binding.", "8.50", "52000.00", "350000.00"]  # Calculation error (8.5*52000 = 442000, not 350000)
    ]
    
    draw_pdf_table(page1, 50, 100, col_widths, row_height, headers, rows_p1)
    
    # Page 2: Continuation of table
    # S.No gaps: we jump from 4 on page 1 to 6 on page 2 (missing 5)
    page2 = doc.new_page(width=842, height=595)
    page2.insert_text((50, 40), "BILL OF QUANTITIES (BOQ) - Page 2", fontname="hebo", fontsize=12)
    
    rows_p2 = [
        ["6", "Providing and laying wet mix macadam (WMM) base course including compaction.", "1500.00", "1800.00", "2700000.00"],
        ["7", "Providing and applying prime coat with bitumen emulsion CSS-1h at 0.75 kg/sqm.", "4500.00", "45.00", "202500.00"],
        ["8", "Providing and laying dense bituminous macadam (DBM) with 4% bitumen binder.", "600.00", "8500.00", "5100000.00"],
        ["9", "Providing and laying bituminous concrete (BC) with 5% PMB binder.", "300.00", "11000.00", "3300000.00"]
    ]
    
    draw_pdf_table(page2, 50, 70, col_widths, row_height, headers, rows_p2)
    
    doc.save(filename)
    doc.close()
    print(f"Generated Large BOQ PDF: {filename}")

if __name__ == "__main__":
    # Create the test PDFs inside backend/tests directory
    os.makedirs("backend/tests", exist_ok=True)
    generate_hindi_pdf("backend/tests/hindi_test.pdf")
    generate_gujarati_pdf("backend/tests/gujarati_test.pdf")
    generate_corrupted_font_pdf("backend/tests/corrupted_font_test.pdf")
    generate_scanned_pdf("backend/tests/scanned_test.pdf")
    generate_large_boq_pdf("backend/tests/large_boq_test.pdf")
    print("All test PDFs generated successfully.")
