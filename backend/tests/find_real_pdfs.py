import os

def find_pdfs():
    scan_paths = [
        r"C:\Users\Admin\Desktop",
        r"C:\Users\Admin\Downloads"
    ]
    
    exclude_keywords = [
        "node_modules", "odoo", ".git", ".venv", "addons", "venv", ".gemini", 
        "AppData", "package-lock.json"
    ]
    
    pdf_list = []
    
    for base_path in scan_paths:
        if not os.path.exists(base_path):
            continue
            
        print(f"Scanning: {base_path}")
        for root, dirs, files in os.walk(base_path):
            # Prune directories in-place to avoid entering excluded paths
            dirs[:] = [d for d in dirs if not any(k in d.lower() for k in exclude_keywords)]
            
            for file in files:
                if file.lower().endswith(".pdf"):
                    full_path = os.path.join(root, file)
                    pdf_list.append((file, full_path, os.path.getsize(full_path)))
                    
    print(f"Total PDFs found: {len(pdf_list)}")
    # Sort by size to check small vs large
    pdf_list.sort(key=lambda x: x[2])
    
    for idx, (name, path, size) in enumerate(pdf_list):
        print(f"{idx+1}. {name} | Size: {size} bytes | Path: {path}")

if __name__ == "__main__":
    find_pdfs()
