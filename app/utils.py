"""
Utility functions: JSON loading, input sanitization, text interpolation
"""

import json
import re
from pathlib import Path


THEMES_DIR = Path("themes")


def load_theme(theme_id: str) -> dict:
    """Load and parse theme JSON."""
    theme_path = THEMES_DIR / f"{theme_id}.json"
    if not theme_path.exists():
        raise FileNotFoundError(f"Theme {theme_id} not found")
    
    with open(theme_path) as f:
        return json.load(f)


def sanitize_input(value: str, max_len: int = 50) -> str:
    """
    Sanitize user input:
    - Trim whitespace
    - Collapse multiple spaces
    - Truncate to max_len
    - Strip unusual characters (optional for MVP)
    """
    # Trim
    value = value.strip()
    
    # Collapse multiple spaces
    value = re.sub(r'\s+', ' ', value)
    
    # Truncate
    value = value[:max_len]
    
    return value


def get_input_default(key: str, inputs_schema: list) -> str:
    """Get default value for an input key."""
    for inp in inputs_schema:
        if inp["key"] == key:
            return inp.get("default", "")
    return ""


def interpolate_text(text: str, inputs: dict, inputs_schema: list) -> str:
    """
    Replace {{placeholder}} with input values.
    Falls back to defaults if missing.
    """
    def replace_placeholder(match):
        key = match.group(1)
        return inputs.get(key, get_input_default(key, inputs_schema))
    
    return re.sub(r'\{\{(\w+)\}\}', replace_placeholder, text)


def count_words(text: str) -> int:
    """Count words in text (simple split)."""
    return len(text.split())
