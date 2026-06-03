import re
from unicode_handler import calculate_unicode_quality_score

# Helper to identify gibberish words
# Words with no vowels or highly unnatural consonant clusters
gibberish_pattern = re.compile(r'\b[bcdfghjklmnpqrstvwxyzBCDFGHJKLMNPQRSTVWXYZ]{5,}\b')
mixed_junk_pattern = re.compile(r'[a-zA-Z]+[^a-zA-Z0-9\s]+[a-zA-Z]+') # e.g. t*e*n*d*e*r or similar garbled structures

# Devanagari gibberish: 4+ consecutive consonants without vowel matras or viramas
deva_gibberish_pattern = re.compile(r'(?:[\u0915-\u0939\u0958-\u095f](?![\u093e-\u094d\u0951-\u0954])){4,}')
# Gujarati gibberish: 4+ consecutive consonants without vowel matras or viramas
guj_gibberish_pattern = re.compile(r'(?:[\u0a95-\u0ab9](?![\u0abe-\u0acd])){4,}')

def detect_page_corruption(text: str, page_num: int, has_images_or_drawings: bool = False) -> dict:
    """
    Analyzes page text for corruption, font errors, and gibberish.
    Returns a dict with corruption score, requires_ocr boolean, and reason.
    """
    cleaned_text = text.strip()
    
    # Case 1: Empty text page but page has images or drawings (classic scanned page)
    if not cleaned_text:
        if has_images_or_drawings:
            return {
                "page": page_num,
                "corruption_score": 1.0,
                "requires_ocr": True,
                "reason": "Scanned page (no text extracted, but images/vectors present)"
            }
        else:
            return {
                "page": page_num,
                "corruption_score": 0.0,
                "requires_ocr": False, # Truly blank page (e.g. empty spacer page)
                "reason": "Blank page"
            }
            
    # Calculate Unicode quality score (1.0 = perfect, 0.0 = corrupt)
    unicode_score = calculate_unicode_quality_score(cleaned_text)
    unicode_corruption = 1.0 - unicode_score
    
    # Calculate Gibberish ratio
    words = cleaned_text.split()
    total_words = len(words)
    
    gibberish_count = 0
    if total_words > 0:
        for word in words:
            # Check for pure consonant gibberish
            if gibberish_pattern.search(word):
                gibberish_count += 1
            # Check for Indic consonant cluster gibberish (drawn isolated or unjoined)
            elif deva_gibberish_pattern.search(word) or guj_gibberish_pattern.search(word):
                gibberish_count += 1
            # Check for word interspersed with special characters (common font encoding failure)
            elif mixed_junk_pattern.search(word):
                gibberish_count += 1
            # Check for words with too many question marks (font decoding failure)
            elif word.count('?') > len(word) * 0.4 and len(word) > 2:
                gibberish_count += 1
                
        gibberish_ratio = gibberish_count / total_words
    else:
        gibberish_ratio = 0.0
        
    # Combine corruption signals: weighted average of Unicode corruption and gibberish ratio
    # If Unicode corruption is high, it heavily influences the score.
    corruption_score = round(unicode_corruption * 0.6 + gibberish_ratio * 0.4, 3)
    
    # OCR Trigger Threshold:
    # Trigger OCR if the corruption score is above 0.25 (25% corruption)
    # OR if the unicode score is extremely low (< 0.85)
    # OR if the gibberish word ratio is above 20%
    requires_ocr = False
    reason = "Quality checks passed"
    
    if corruption_score > 0.25:
        requires_ocr = True
        reason = f"High corruption score ({corruption_score})"
    elif unicode_score < 0.85:
        requires_ocr = True
        reason = f"Poor unicode score ({unicode_score})"
    elif gibberish_ratio > 0.20:
        requires_ocr = True
        reason = f"High gibberish word ratio ({round(gibberish_ratio, 2)})"
        
    return {
        "page": page_num,
        "corruption_score": corruption_score,
        "requires_ocr": requires_ocr,
        "reason": reason
    }
