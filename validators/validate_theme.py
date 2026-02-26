#!/usr/bin/env python3
"""
validate_theme.py — CLI validator for theme JSON

Usage:
  python validators/validate_theme.py [theme_id]
  python validators/validate_theme.py forest
  python validators/validate_theme.py  (validates all themes)
"""

import json
import sys
from pathlib import Path
import re

THEMES_DIR = Path("themes")


def count_words(text: str) -> int:
    """Count words (simple split on whitespace)."""
    return len(text.split())


def validate_theme(theme_path: Path) -> dict:
    """
    Validate a single theme file.
    Returns dict with {valid: bool, errors: [str], warnings: [str]}
    """
    errors = []
    warnings = []
    
    # Load JSON
    try:
        with open(theme_path) as f:
            theme = json.load(f)
    except json.JSONDecodeError as e:
        return {
            "valid": False,
            "errors": [f"Invalid JSON: {e}"],
            "warnings": [],
            "theme_id": theme_path.stem
        }
    except FileNotFoundError:
        return {
            "valid": False,
            "errors": [f"File not found: {theme_path}"],
            "warnings": [],
            "theme_id": theme_path.stem
        }
    
    theme_id = theme.get("id", theme_path.stem)
    
    # Check required top-level keys
    required_keys = ["id", "name", "description", "age_band", "inputs", "scenes", "ending"]
    for key in required_keys:
        if key not in theme:
            errors.append(f"Missing required key: '{key}'")
    
    if errors:
        return {"valid": False, "errors": errors, "warnings": warnings, "theme_id": theme_id}
    
    # Check inputs
    inputs = theme.get("inputs", [])
    if not isinstance(inputs, list):
        errors.append("'inputs' must be a list")
    else:
        for i, inp in enumerate(inputs):
            if not isinstance(inp, dict) or "key" not in inp or "default" not in inp:
                errors.append(f"inputs[{i}]: missing 'key' or 'default'")
    
    # Check scenes
    scenes = theme.get("scenes", [])
    if not isinstance(scenes, list):
        errors.append("'scenes' must be a list")
    elif len(scenes) != 3:
        errors.append(f"Must have exactly 3 scenes, got {len(scenes)}")
    else:
        for scene_idx, scene in enumerate(scenes):
            scene_id = scene.get("scene_id")
            
            # Validate scene structure
            if "text" not in scene:
                errors.append(f"Scene {scene_id}: missing 'text'")
            if "choices" not in scene:
                errors.append(f"Scene {scene_id}: missing 'choices'")
            elif len(scene["choices"]) != 2:
                errors.append(f"Scene {scene_id}: must have exactly 2 choices, got {len(scene['choices'])}")
            else:
                # Validate choices
                for choice_idx, choice in enumerate(scene["choices"]):
                    choice_id = choice.get("choice_id", f"{scene_id}-{choice_idx}")
                    required_choice_keys = ["choice_id", "text", "tag", "consequence", "next_scene"]
                    for key in required_choice_keys:
                        if key not in choice:
                            errors.append(f"Scene {scene_id}, Choice {choice_id}: missing '{key}'")
            
            # Check educational moment (only scene 2 should have it)
            edu = scene.get("educational_moment")
            if scene_id == 2 and edu:
                if not isinstance(edu, dict) or "type" not in edu:
                    errors.append(f"Scene 2: educational_moment must have 'type'")
                elif edu["type"] not in ["count", "shape", "rhythm"]:
                    errors.append(f"Scene 2: educational_moment type must be 'count', 'shape', or 'rhythm', got '{edu['type']}'")
            elif scene_id != 2 and edu:
                warnings.append(f"Scene {scene_id}: educational_moment should only be in Scene 2")
    
    # Check ending
    ending = theme.get("ending", {})
    if not isinstance(ending, dict):
        errors.append("'ending' must be a dict")
    else:
        if "base_text" not in ending:
            errors.append("ending: missing 'base_text'")
        if "reflections" not in ending:
            errors.append("ending: missing 'reflections'")
        if "closing_variants" not in ending:
            errors.append("ending: missing 'closing_variants'")
        elif not isinstance(ending.get("closing_variants"), list) or len(ending["closing_variants"]) == 0:
            errors.append("ending: 'closing_variants' must be non-empty list")
    
    # Word count validation (worst-case interpolation)
    # Use defaults for all inputs
    defaults = {inp["key"]: inp["default"] for inp in inputs}
    
    for scene_idx, scene in enumerate(scenes):
        scene_id = scene.get("scene_id")
        scene_text = scene.get("text", "")
        # Simple interpolation with defaults
        for key, default in defaults.items():
            scene_text = scene_text.replace(f"{{{{{key}}}}}", default)
        word_count = count_words(scene_text)
        if word_count > 55:
            errors.append(f"Scene {scene_id}: text has {word_count} words (max 55 after interpolation)")
        elif word_count < 20:
            warnings.append(f"Scene {scene_id}: text has only {word_count} words (consider >= 20)")
    
    # Check for shame language in text
    shame_words = ["wrong", "failed", "oops", "bad", "naughty"]
    for scene_idx, scene in enumerate(scenes):
        scene_id = scene.get("scene_id")
        text_to_check = " ".join([
            scene.get("text", ""),
            *[c.get("consequence", "") for c in scene.get("choices", [])]
        ]).lower()
        for word in shame_words:
            if word in text_to_check:
                errors.append(f"Scene {scene_id}: contains shame language ('{word}')")
    
    # Check ending for shame language
    ending_text = " ".join([
        ending.get("base_text", ""),
        *[r.get("text", "") for r in ending.get("reflections", [])],
        *ending.get("closing_variants", [])
    ]).lower()
    for word in shame_words:
        if word in ending_text:
            errors.append(f"ending: contains shame language ('{word}')")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "theme_id": theme_id
    }


def main():
    """Run validation."""
    if len(sys.argv) > 1:
        # Validate specific theme
        theme_id = sys.argv[1]
        theme_path = THEMES_DIR / f"{theme_id}.json"
        results = [validate_theme(theme_path)]
    else:
        # Validate all themes
        results = []
        for theme_file in sorted(THEMES_DIR.glob("*.json")):
            results.append(validate_theme(theme_file))
    
    # Print results
    for result in results:
        theme_id = result["theme_id"]
        status = "✓ PASS" if result["valid"] else "✗ FAIL"
        print(f"\n{status} — {theme_id}")
        
        if result["errors"]:
            print("  Errors:")
            for error in result["errors"]:
                print(f"    • {error}")
        
        if result["warnings"]:
            print("  Warnings:")
            for warning in result["warnings"]:
                print(f"    • {warning}")
    
    # Exit code
    all_valid = all(r["valid"] for r in results)
    sys.exit(0 if all_valid else 1)


if __name__ == "__main__":
    main()
