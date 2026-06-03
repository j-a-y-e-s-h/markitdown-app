import unittest
import sys
import os

# Add parent app directory to path so we can import backend modules
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))

from unicode_handler import repair_indic_text, calculate_unicode_quality_score
from corruption_detector import detect_page_corruption
from table_reconstructor import reconstruct_markdown_tables, parse_markdown_table
from boq_validator import validate_boq_table

class TestPipeline(unittest.TestCase):
    
    def test_indic_unicode_matra_swap(self):
        """Verify matra reordering for Devanagari and Gujarati scripts."""
        # Devanagari Matra swapping test
        # Misplaced vowel sign I U+093F ('ि') before consonant KA U+0915 ('क')
        misplaced_deva = '\u093f\u0915'  # visual: 'िक'
        repaired_deva = repair_indic_text(misplaced_deva)
        self.assertEqual(repaired_deva, '\u0915\u093f') # logical: 'कि'
        
        # Gujarati Matra swapping test
        # Misplaced vowel sign I U+0ABF ('િ') before consonant KA U+0A95 ('ક')
        misplaced_guj = '\u0abf\u0a95'  # visual: 'િક'
        repaired_guj = repair_indic_text(misplaced_guj)
        self.assertEqual(repaired_guj, '\u0a95\u0abf') # logical: 'કિ'

    def test_page_corruption_detection(self):
        """Verify that page corruption detects low quality and triggers OCR fallback."""
        # 1. Clean Text Page
        clean_text = "Tender document for infrastructure development in New Delhi. Quantity: 100 MT."
        stats = detect_page_corruption(clean_text, 1)
        self.assertFalse(stats["requires_ocr"])
        self.assertLess(stats["corruption_score"], 0.1)

        # 2. Corrupt Text Page (Private Use Area chars & gibberish)
        corrupt_text = "Te\ue001nd\ue002er \ufffd\ufffd\ufffd doc bcdfg jklmnpqrst"
        stats = detect_page_corruption(corrupt_text, 2)
        self.assertTrue(stats["requires_ocr"])
        self.assertGreater(stats["corruption_score"], 0.25)
        
        # 3. Scanned blank page with graphics
        stats = detect_page_corruption("", 3, has_images_or_drawings=True)
        self.assertTrue(stats["requires_ocr"])
        self.assertEqual(stats["corruption_score"], 1.0)

    def test_table_row_repair(self):
        """Verify that fragmented table cells (split lines) are repaired and joined."""
        fragmented_table = (
            "| Sl.No | Description | Unit |\n"
            "|---|---|---|\n"
            "| 1 | Excavation work in | Cum |\n"
            "| | soft soil and clay | |\n"
            "| 2 | PCC concrete work | Cum |\n"
        )
        repaired = reconstruct_markdown_tables(fragmented_table)
        parsed = parse_markdown_table(repaired)
        
        # Original has 3 rows (excluding header & separator)
        # Reconstructed should have merged the fragment into row 1, resulting in 2 rows.
        self.assertEqual(len(parsed["rows"]), 2)
        # Check that row 1's description was joined
        self.assertEqual(parsed["rows"][0][1], "Excavation work in soft soil and clay")
        self.assertEqual(parsed["rows"][0][0], "1")
        self.assertEqual(parsed["rows"][1][0], "2")

    def test_boq_math_and_serial_validation(self):
        """Verify that serial number gaps and Qty*Rate mismatches are flagged."""
        headers = ["S.No", "Description", "Qty", "Rate", "Amount"]
        rows = [
            ["1", "Excavation", "10", "150.00", "1500.00"],  # correct math
            ["2", "PCC Work", "5", "100.00", "400.00"],      # calculation error (5*100 = 500)
            ["4", "RCC Work", "2", "200.00", "400.00"]       # gap in serials (missing 3)
        ]
        
        results = validate_boq_table(headers, rows)
        
        # Assert math calculation error is flagged
        self.assertEqual(len(results["calculation_errors"]), 1)
        self.assertIn("Row 2: Calculation Error", results["calculation_errors"][0])
        
        # Assert missing serial number (3) is flagged
        self.assertEqual(len(results["missing_rows"]), 1)
        self.assertIn("Missing Serial Number 3", results["missing_rows"][0])

if __name__ == '__main__':
    unittest.main()
