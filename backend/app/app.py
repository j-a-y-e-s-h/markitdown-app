import os
import time
import tempfile
import shutil
from typing import Optional
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from markitdown import MarkItDown

# Production limits
MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "application/vnd.ms-powerpoint",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel",
    "text/html",
    "text/plain",
    "image/png",
    "image/jpeg",
    "image/webp",
    "audio/mpeg",
    "audio/wav",
    "application/zip",
}

# Advanced pipeline imports
from pipeline import process_pdf_document

app = FastAPI(title="MarkItDown API Gateway")

# Enable CORS so the React frontend can make requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "service": "markitdown-api"}

@app.post("/api/convert")
def convert_file(
    file: UploadFile = File(...),
    llm_enabled: bool = Form(False),
    openai_api_key: Optional[str] = Form(None),
    openai_model: Optional[str] = Form(None)
):
    start_time = time.time()

    # ── Guard: MIME type check ────────────────────────────────────────────────
    content_type = (file.content_type or "").split(";")[0].strip().lower()
    filename = file.filename or "upload"
    _, ext = os.path.splitext(filename)
    ext = ext.lower()
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported Media Type: '{content_type}'. Upload a PDF, Office document, HTML, image, audio, or ZIP file."
        )

    # ── Guard: file size check ────────────────────────────────────────────────
    # Read the file into memory to measure size before writing to disk.
    file_bytes = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Payload Too Large: maximum allowed upload size is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
        )
    
    temp_file_path = None
    try:
        # Create a named temporary file and write the already-buffered bytes
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as temp_file:
            temp_file.write(file_bytes)
            temp_file_path = temp_file.name
            
        filesize = os.path.getsize(temp_file_path)
        
        # Route depending on file type
        if ext == ".pdf":
            # PDF File -> Run advanced extraction pipeline
            markdown_content, quality_report = process_pdf_document(
                temp_file_path,
                llm_enabled=llm_enabled,
                openai_api_key=openai_api_key,
                openai_model=openai_model or "gpt-4o"
            )
        else:
            # Non-PDF File -> Fall back to default MarkItDown converter
            md = None
            if llm_enabled and (openai_api_key or os.environ.get("OPENAI_API_KEY")):
                from openai import OpenAI
                api_key = openai_api_key or os.environ.get("OPENAI_API_KEY")
                client = OpenAI(api_key=api_key)
                md = MarkItDown(llm_client=client, llm_model=openai_model or "gpt-4o")
            else:
                md = MarkItDown()
                
            result = md.convert(temp_file_path)
            markdown_content = result.text_content
            
            # Return a default full quality report for non-PDF files
            quality_report = {
                "pages": 1,
                "rows": 0,
                "missing_rows": [],
                "duplicate_rows": [],
                "column_shift_errors": [],
                "calculation_errors": [],
                "ocr_pages": [],
                "unicode_score": 100,
                "table_score": 100,
                "boq_score": 100,
                "overall_score": 100
            }
            
        elapsed_time = time.time() - start_time
        
        return {
            "success": True,
            "markdown": markdown_content,
            "quality_report": quality_report,
            "filename": filename,
            "filesize": filesize,
            "conversion_time_seconds": round(elapsed_time, 3)
        }
        
    except Exception as e:
        elapsed_time = time.time() - start_time
        # Create a dummy quality report for failed states
        err_report = {
            "pages": 1,
            "rows": 0,
            "missing_rows": [],
            "duplicate_rows": [],
            "column_shift_errors": [],
            "calculation_errors": [],
            "ocr_pages": [],
            "unicode_score": 0,
            "table_score": 0,
            "boq_score": 0,
            "overall_score": 0
        }
        return {
            "success": False,
            "error": str(e),
            "filename": filename,
            "quality_report": err_report,
            "conversion_time_seconds": round(elapsed_time, 3)
        }
        
    finally:
        # Clean up temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except Exception:
                pass

if __name__ == "__main__":
    import uvicorn
    # Expose globally on local network
    uvicorn.run(app, host="0.0.0.0", port=8000)
