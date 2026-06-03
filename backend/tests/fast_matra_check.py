import os
import fitz
import re
import sys

try:
    sys.stdout.reconfigure(encoding='utf-8')
except AttributeError:
    pass

def scan_for_matra_errors():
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
    
    # Matches a misplaced vowel sign U+093F/U+0ABF (i.e. not preceded by an Indic consonant or halant)
    hindi_error_pattern = re.compile(r'(?:^|\s|[^\u0915-\u0939\u0958-\u095f\u094d])\u093f')
    guj_error_pattern = re.compile(r'(?:^|\s|[^\u0a95-\u0ab9\u0acd])\u0abf')
    
    print("STARTING MATRA ERROR SCAN...", flush=True)
    
    visited = set()
    for base_path in scan_paths:
        if not os.path.exists(base_path):
            continue
            
        for root, dirs, files in os.walk(base_path):
            dirs[:] = [d for d in dirs if not any(k in d.lower() for k in exclude_keywords)]
            
            for file in files:
                if file.lower().endswith(".pdf") and "sitemap" not in file.lower():
                    full_path = os.path.join(root, file)
                    if full_path in visited:
                        continue
                    visited.add(full_path)
                    
                    try:
                        doc = fitz.open(full_path)
                        for idx, page in enumerate(doc):
                            text = page.get_text()
                            h_errs = list(hindi_error_pattern.finditer(text))
                            g_errs = list(guj_error_pattern.finditer(text))
                            
                            if h_errs or g_errs:
                                print(f"FILE: {file} | Path: {full_path}")
                                if h_errs:
                                    print(f"  Page {idx+1}: Found {len(h_errs)} misplaced Hindi matras.")
                                    # Print first match context
                                    m = h_errs[0]
                                    start = max(0, m.start() - 15)
                                    end = min(len(text), m.end() + 15)
                                    print(f"    Context: {repr(text[start:end])}")
                                if g_errs:
                                    print(f"  Page {idx+1}: Found {len(g_errs)} misplaced Gujarati matras.")
                                    m = g_errs[0]
                                    start = max(0, m.start() - 15)
                                    end = min(len(text), m.end() + 15)
                                    print(f"    Context: {repr(text[start:end])}")
                        doc.close()
                    except Exception as e:
                        pass
                        
    print("MATRA ERROR SCAN COMPLETED.", flush=True)

if __name__ == "__main__":
    scan_for_matra_errors()
