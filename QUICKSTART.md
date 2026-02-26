# Bedtime Stories — Quick Start

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the app:
```bash
python main.py
```

Visit http://localhost:8080

## Folder Structure

```
bedtime-stories/
├── main.py                 # FastAPI app (routes + rendering)
├── requirements.txt        # Python dependencies
├── app/
│   └── utils.py           # JSON loader, sanitizer, interpolator
├── themes/
│   └── forest.json        # Example theme (v2 data model)
├── validators/
│   └── validate_theme.py  # CLI validator
├── templates/
│   ├── base.html          # Base layout
│   ├── home.html          # Theme select
│   ├── word_entry.html    # Input form
│   ├── story_scene.html   # Story page
│   └── ending.html        # Ending + replay
└── static/
    └── style.css          # Design system (color tokens + layout)
```

## Validate Themes

```bash
# Validate all themes
python validators/validate_theme.py

# Validate specific theme
python validators/validate_theme.py forest
```

Checks:
- Required JSON keys present
- Exactly 3 scenes, 2 choices per scene
- Scene 2 has optional educational moment (type: count|shape|rhythm)
- No shame language
- Word count <= 55 per scene (worst-case interpolation)

## Add a New Theme

1. Create `themes/space.json` following the v2 data model
2. Run validator: `python validators/validate_theme.py space`
3. Restart the app; it will appear on home

## Development Notes

### State Management
Currently uses simple dict in memory (Phase 0). Phase 1 will use signed cookies.

### Rendering
All templates inherit from `base.html`. Each page:
- Loads theme JSON
- Interpolates placeholders (with fallback to defaults)
- Renders Jinja template with data

### Routes
- `GET /` → Home (theme select)
- `GET /theme/{id}/start` → Word entry form
- `POST /theme/{id}/start` → Initialize session, redirect to scene 1
- `GET /theme/{id}/scene/{n}` → Render scene
- `POST /theme/{id}/scene/{n}` → Handle choice, append tag, navigate
- `GET /theme/{id}/ending` → Ending with reflections

## Next Steps

- [ ] Implement signed cookie session storage
- [ ] Create Space theme
- [ ] Mobile QA pass
- [ ] Add basic analytics (page view, replay count)
- [ ] Parent feedback loop (5 families)
