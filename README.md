# Bedtime Stories

Interactive bedtime stories for ages 3–5. Parents and children pick a theme, fill in a few words (character name, color, friend), and read a short branching story together — three scenes, two choices each, a warm ending.

Built with FastAPI + Jinja2, no JavaScript required.

---

## Quick Start

```bash
pip install -r requirements.txt
python main.py
```

Open [http://localhost:8080](http://localhost:8080).

---

## Project Structure

```text
bedtime-stories/
├── main.py                  # FastAPI routes
├── requirements.txt
├── app/
│   └── utils.py             # load_theme, sanitize_input, interpolate_text
├── themes/
│   ├── forest.json
│   ├── space.json
│   └── ocean.json
├── validators/
│   └── validate_theme.py    # CLI schema + content validator
├── templates/
│   ├── base.html
│   ├── home.html            # Theme select
│   ├── word_entry.html      # Input form
│   ├── story_scene.html     # Scene + 2 choices
│   └── ending.html          # Ending + replay
├── static/
│   └── style.css            # Design tokens + layout
└── tests/
    └── test_app.py          # pytest suite
```

---

## Theme Data Model

Each theme is a JSON file in `themes/`. Structure:

```json
{
  "id": "forest",
  "name": "Forest",
  "description": "A gentle woodland adventure",
  "age_band": "3-5",
  "inputs": [
    { "key": "character_name", "label": "Character Name", "default": "Friend", "max_len": 20 },
    { "key": "color",          "label": "Color",          "default": "golden", "max_len": 16 },
    { "key": "friend_name",    "label": "Friend",         "default": "Bunny",  "max_len": 20 },
    { "key": "power",          "label": "Special Power",  "default": "super listening", "max_len": 24, "optional": true }
  ],
  "scenes": [ /* exactly 3 scenes, each with 2 choices */ ],
  "ending": {
    "base_text": "...",
    "reflections": [ { "if_any_tags": ["helping"], "text": "..." } ],
    "closing_variants": ["...", "..."],
    "educational_recap": null
  }
}
```

Placeholders use `{{key}}` syntax and are interpolated at render time.

---

## Validate Themes

```bash
# All themes
python validators/validate_theme.py

# One theme
python validators/validate_theme.py forest
```

Checks: required keys · exactly 3 scenes · 2 choices per scene · word count ≤ 55 · no shame language.

---

## Run Tests

```bash
pip install pytest httpx
pytest tests/ -v
```

---

## Add a New Theme

1. Create `themes/<id>.json` following the data model above.
2. Validate: `python validators/validate_theme.py <id>`
3. Restart the app — it auto-discovers all `.json` files in `themes/`.

---

## Routes

| Method | Path | Description |
| ------ | ---- | ----------- |
| GET | `/` | Home — theme select |
| GET | `/theme/{id}/start` | Word entry form |
| POST | `/theme/{id}/start` | Initialize session, redirect to scene 1 |
| GET | `/theme/{id}/scene/{n}` | Render scene n |
| POST | `/theme/{id}/scene/{n}` | Handle choice, navigate |
| GET | `/theme/{id}/ending` | Ending with reflections |

---

## Design Principles

- One screen, one task — no scroll required on mobile
- Max 30–50 words per scene (three short sentences)
- Two choices only — never three
- No negative language: no "Wrong," "Oops," "You failed"
- Co-read guidance footer on every scene: *Read slowly. Pause after each sentence.*
- Progress indicator: `• ○ ○` — no numbers, no percentages
