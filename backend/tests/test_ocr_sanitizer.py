import sys, re
sys.stdout.reconfigure(encoding='utf-8')

def sanitize_ocr(text: str) -> str:
    stripped = text.strip()
    stripped = re.sub(r'^```(?:markdown)?\r?\n', '', stripped)
    stripped = re.sub(r'\n?```\s*$', '', stripped)
    return stripped.strip()

test_cases = [
    # (description, input, should_change)
    ("Wrapped table (common GPT-4o output)",
     "```markdown\n| A | B |\n|---|---|\n| 1 | 2 |\n```",
     True),
    ("Clean table (no fence - must NOT change)",
     "| A | B |\n|---|---|\n| 1 | 2 |",
     False),
    ("Plain text (no fence - must NOT change)",
     "Some plain extracted text.",
     False),
    ("Backtick only (no language tag)",
     "```\n| A | B |\n|---|---|\n```",
     True),
]

for desc, inp, should_change in test_cases:
    out = sanitize_ocr(inp)
    changed = (out != inp)
    status = "OK" if (changed == should_change) else "FAIL"
    print(f"[{status}] {desc}: changed={changed}")
    if status == "FAIL":
        print(f"  Expected change={should_change}")
        print(f"  IN : {repr(inp[:60])}")
        print(f"  OUT: {repr(out[:60])}")
