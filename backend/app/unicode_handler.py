import re

# Devanagari Unicode ranges
DEVA_VOWEL_I = '\u093f'
DEVA_VIRAMA = '\u094d'
# Consonants include standard consonants plus nukta-modified versions. Include combining Nukta (U+093C) and U+0933 (Lla)
DEVA_CONSONANTS_CLASS = r'(?:[\u0915-\u0939\u0958-\u095f\u0933]\u093c?)'
DEVA_CLUSTER = r'(?:' + DEVA_CONSONANTS_CLASS + DEVA_VIRAMA + r'[\u200c\u200d]?)*' + DEVA_CONSONANTS_CLASS

# Gujarati Unicode ranges. Include combining Nukta (U+0ABC)
GUJ_VOWEL_I = '\u0abf'
GUJ_VIRAMA = '\u0acd'
GUJ_CONSONANTS_CLASS = r'(?:[\u0a95-\u0ab9]\u0abc?)'
GUJ_CLUSTER = r'(?:' + GUJ_CONSONANTS_CLASS + GUJ_VIRAMA + r'[\u200c\u200d]?)*' + GUJ_CONSONANTS_CLASS

# Regex patterns to detect misplaced vowel signs (drawn before consonant clusters)
deva_swap_pattern = re.compile(r'(' + DEVA_VOWEL_I + r')(' + DEVA_CLUSTER + r')')
guj_swap_pattern = re.compile(r'(' + GUJ_VOWEL_I + r')(' + GUJ_CLUSTER + r')')

def count_misplaced_matras(text: str) -> int:
    """
    Counts the number of misplaced short i matras U+093F/U+0ABF in a text block.
    A matra is misplaced if it is NOT preceded by an Indic consonant, Nukta, or virama.
    """
    hindi_pattern = re.compile(r'(?:^|\s|[^\u0915-\u0939\u0958-\u095f\u0933\u094d\u093c])\u093f')
    guj_pattern = re.compile(r'(?:^|\s|[^\u0a95-\u0ab9\u0acd\u0abc])\u0abf')
    return len(hindi_pattern.findall(text)) + len(guj_pattern.findall(text))

def repair_indic_text(text: str) -> str:
    """
    Repair visual matra positioning errors (typical in pdfminer/pdfplumber extractions of Hindi/Gujarati).
    Swaps misplaced vowel sign 'i' matras to appear after their consonant clusters.
    ONLY runs if visual order matras are detected to avoid corrupting correct logical-order text.
    """
    if not text:
        return ""
    
    # Check if there are misplaced matras in Hindi or Gujarati
    if count_misplaced_matras(text) > 0:
        # 1. Swap Devanagari (Hindi) vowel sign I
        text = deva_swap_pattern.sub(r'\2\1', text)
        
        # 2. Swap Gujarati vowel sign I
        text = guj_swap_pattern.sub(r'\2\1', text)
        
        # 3. Handle duplicate joining/combining characters if any
        text = re.sub(r'(\u094d)\u094d+', r'\1', text)
        text = re.sub(r'(\u0acd)\u0acd+', r'\1', text)
    
    return text

def calculate_unicode_quality_score(text: str) -> float:
    """
    Evaluates the quality of text by scanning for replacement characters (U+FFFD),
    Private Use Area (PUA) characters, and unusual character patterns.
    Returns a score between 0.0 (totally corrupt) and 1.0 (perfectly valid).
    """
    if not text:
        return 1.0
        
    total_chars = len(text)
    corrupt_chars = 0
    
    for char in text:
        code = ord(char)
        # Check for Unicode Replacement Character
        if char == '\ufffd':
            corrupt_chars += 1.0
        # Check for Private Use Area (PUA) range U+E000 to U+F8FF (Plane 0),
        # Plane 15 PUA (U+F0000 - U+FFFFD), and Plane 16 PUA (U+100000 - U+10FFFD)
        elif (0xe000 <= code <= 0xf8ff) or (0xf0000 <= code <= 0xffffd) or (0x100000 <= code <= 0x10fffd):
            corrupt_chars += 1.0
            
    # Calculate score based on characters
    char_score = 1.0 - (corrupt_chars / total_chars) if total_chars > 0 else 1.0
    
    # Scan for matras separated by spaces or hanging alone, which indicates layout corruption
    hanging_matras = len(re.findall(r'\s+[\u093f\u0abf]', text))
    hanging_score = 1.0 - (hanging_matras / (total_chars / 20.0 + 1.0))
    hanging_score = max(0.0, min(1.0, hanging_score))
    
    return round(char_score * 0.7 + hanging_score * 0.3, 3)
