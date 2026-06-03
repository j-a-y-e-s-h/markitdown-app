import os
import fitz
import re
import sys

# Force unbuffered stdout
sys.stdout.reconfigure(encoding='utf-8')

def classify_document(path: str):
    try:
        doc = fitz.open(path)
        if doc.is_encrypted:
            doc.close()
            return None
            
        num_pages = len(doc)
        if num_pages == 0:
            doc.close()
            return None
            
        has_devanagari = False
        has_gujarati = False
        has_english = False
        
        total_chars = 0
        scanned_pages = 0
        
        # Check first 5 pages for text content
        sample_pages = min(5, num_pages)
        text_content = []
        
        table_headers_found = False
        
        for i in range(sample_pages):
            try:
                page = doc.load_page(i)
                text = page.get_text("text")
            except Exception:
                continue
                
            text_content.append(text)
            total_chars += len(text)
            
            # Check if page has drawings/images but no text (classic scanned)
            has_graphics = len(page.get_images()) > 0 or len(page.get_drawings()) > 0
            if len(text.strip()) < 50 and has_graphics:
                scanned_pages += 1
                
            # Detect character ranges
            if re.search(r'[\u0900-\u097f]', text):
                has_devanagari = True
            if re.search(r'[\u0a80-\u0aff]', text):
                has_gujarati = True
            if re.search(r'[a-zA-Z]', text):
                has_english = True
                
            # Detect if it's a BOQ by scanning for table headers
            if any(w in text.lower() for w in ['qty', 'quantity', 'rate', 'amount', 'uom', 'sl.no', 's.no', 'total amount']):
                table_headers_found = True
                
        doc.close()
        
        # Classify
        is_scanned = (scanned_pages == sample_pages) or (total_chars < 100 and num_pages > 0)
        
        category = "other"
        if is_scanned:
            category = "scanned"
        elif has_devanagari and has_gujarati:
            category = "mixed"
        elif has_devanagari:
            category = "hindi"
        elif has_gujarati:
            category = "gujarati"
        elif table_headers_found:
            category = "boq"
            
        return {
            "path": path,
            "filename": os.path.basename(path),
            "pages": num_pages,
            "category": category,
            "has_devanagari": has_devanagari,
            "has_gujarati": has_gujarati,
            "has_english": has_english,
            "is_boq": table_headers_found
        }
    except Exception as e:
        return None

def scan_and_classify_all():
    scan_paths = [
        r"C:\Users\Admin\Desktop\data",
        r"C:\Users\Admin\Desktop\FIleeesss",
        r"C:\Users\Admin\Desktop\FILES",
        r"C:\Users\Admin\Desktop\things",
        r"C:\Users\Admin\Desktop\test",
        r"C:\Users\Admin\Downloads"
    ]
    
    exclude_keywords = [
        "node_modules", "odoo", ".git", ".venv", "addons", "venv", ".gemini", 
        "appdata", "package-lock.json", "backup", "datahandler", "construction-animation-website"
    ]
    
    visited = set()
    
    print("STARTING SCAN...", flush=True)
    
    for base_path in scan_paths:
        if not os.path.exists(base_path):
            continue
            
        for root, dirs, files in os.walk(base_path):
            # Prune directories in-place
            dirs[:] = [d for d in dirs if not any(k in d.lower() for k in exclude_keywords)]
            
            for file in files:
                if file.lower().endswith(".pdf"):
                    # Ignore sitemaps
                    if "sitemap" in file.lower():
                        continue
                    full_path = os.path.join(root, file)
                    if full_path in visited:
                        continue
                    visited.add(full_path)
                    
                    info = classify_document(full_path)
                    if info:
                        print(f"CLASSIFIED|{info['category']}|{info['pages']}|{info['filename']}|{info['path']}", flush=True)
                        
    print("SCAN COMPLETED.", flush=True)
            
if __name__ == "__main__":
    scan_and_classify_all()
