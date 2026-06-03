import os
import fitz
import re
import sys

try:
    sys.stdout.reconfigure(encoding='utf-8')
except AttributeError:
    pass

def scan():
    base_path = r"C:\Users\Admin\Desktop\BackUp"
    if not os.path.exists(base_path):
        print("Backup path not found.")
        return
        
    devanagari_count = 0
    gujarati_count = 0
    
    print("Scanning backup for Indic character PDFs...")
    for root, dirs, files in os.walk(base_path):
        # Skip odoo/node_modules/addons
        dirs[:] = [d for d in dirs if not any(k in d.lower() for k in ["odoo", "node_modules", "addons", ".git"])]
        
        for file in files:
            if file.lower().endswith(".pdf"):
                path = os.path.join(root, file)
                try:
                    doc = fitz.open(path)
                    if len(doc) > 0:
                        text = doc[0].get_text()
                        has_deva = bool(re.search(r'[\u0900-\u097f]', text))
                        has_guj = bool(re.search(r'[\u0a80-\u0aff]', text))
                        if has_deva:
                            devanagari_count += 1
                            print(f"DEVA|{file}|{path}", flush=True)
                        if has_guj:
                            gujarati_count += 1
                            print(f"GUJ|{file}|{path}", flush=True)
                    doc.close()
                except Exception:
                    pass
                    
    print(f"Scan finished. Devanagari files: {devanagari_count}, Gujarati files: {gujarati_count}")

if __name__ == "__main__":
    scan()
