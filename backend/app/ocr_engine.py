import re
import base64
import logging
import fitz
from typing import Dict, Type
from openai import OpenAI
import openai

logger = logging.getLogger(__name__)

# Maximum wall-clock time (seconds) to wait for a single OpenAI Vision OCR call.
OCR_REQUEST_TIMEOUT_SECONDS = 90

class OCRProvider:
    """
    Abstract base class for OCR providers.
    All custom OCR integrations must inherit from this class.
    """
    def extract(self, image_bytes: bytes) -> str:
        raise NotImplementedError("OCR Providers must implement the extract method.")

class OpenAIOCRProvider(OCRProvider):
    """
    OCR provider that leverages OpenAI's GPT-4o Vision models
    to extract high-fidelity document layout and multilingual text.
    """
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.api_key = api_key
        self.model = model

    def extract(self, image_bytes: bytes) -> str:
        if not self.api_key:
            raise ValueError("OpenAI API Key is required for OpenAIOCRProvider.")
            
        # Encode image bytes to base64
        base64_image = base64.b64encode(image_bytes).decode('utf-8')
        
        client = OpenAI(api_key=self.api_key)
        
        prompt = (
            "Perform OCR on this document page. Extract all text and preserve formatting. "
            "For tables, extract them into clean Markdown table format. "
            "For Indic text (Hindi/Gujarati), transcribe the glyphs accurately. "
            "Output the result in clean Markdown format. Do not add any markdown backticks "
            "(```markdown) or conversational text around your output. Return only the page content."
        )
        
        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                temperature=0.0,
                timeout=OCR_REQUEST_TIMEOUT_SECONDS
            )
        except openai.APITimeoutError:
            logger.error(
                "OpenAI OCR request timed out after %s seconds (model=%s).",
                OCR_REQUEST_TIMEOUT_SECONDS, self.model
            )
            raise RuntimeError(
                f"OCR request timed out after {OCR_REQUEST_TIMEOUT_SECONDS}s. "
                "The OpenAI API did not respond in time."
            )
        except openai.APIError as exc:
            logger.error("OpenAI API error during OCR: %s", exc)
            raise RuntimeError(f"OCR failed due to OpenAI API error: {exc}") from exc

        raw = response.choices[0].message.content.strip()
        # GPT-4o occasionally wraps output in ```markdown ... ``` despite prompt instruction.
        # Strip leading/trailing code fences only; preserve internal content.
        raw = re.sub(r'^```(?:markdown)?\r?\n', '', raw)
        raw = re.sub(r'\n?```\s*$', '', raw)
        return raw.strip()

# Registry to support pluggable OCR providers
_ocr_registry: Dict[str, Type[OCRProvider]] = {
    "openai": OpenAIOCRProvider
}

def register_ocr_provider(name: str, provider_class: Type[OCRProvider]):
    """Register a new custom OCR provider."""
    _ocr_registry[name.lower()] = provider_class

def get_ocr_provider(name: str, **kwargs) -> OCRProvider:
    """Instantiate and return the requested OCR provider."""
    name_lower = name.lower()
    if name_lower not in _ocr_registry:
        raise ValueError(f"OCR Provider '{name}' is not registered. Available: {list(_ocr_registry.keys())}")
    return _ocr_registry[name_lower](**kwargs)

def convert_pdf_page_to_image(pdf_path: str, page_num: int, zoom: float = 2.0) -> bytes:
    """
    Renders a PDF page to PNG bytes using PyMuPDF (fitz) at a high DPI (scale factor).
    DPI scaling ensures high text readability for the OCR engine.
    """
    doc = fitz.open(pdf_path)
    try:
        page = doc.load_page(page_num)
        # Apply matrix zoom scale (2.0 scale = 144 DPI, ideal for OCR)
        matrix = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        return pix.tobytes("png")
    finally:
        doc.close()
