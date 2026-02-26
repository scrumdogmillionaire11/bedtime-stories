"""
Bedtime Stories — FastAPI app
MVP: server-rendered HTML with signed cookies for state
"""

import uuid
from typing import Optional

from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.utils import load_theme, sanitize_input, interpolate_text, THEMES_DIR

import random

app = FastAPI(title="Bedtime Stories")

# Static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Jinja setup
env = Environment(
    loader=FileSystemLoader("templates"),
    autoescape=select_autoescape(["html", "xml"])
)

# In-memory session store — keyed by UUID cookie "sid"
_sessions: dict[str, dict] = {}


def get_session(request: Request) -> Optional[dict]:
    sid = request.cookies.get("sid")
    return _sessions.get(sid) if sid else None


def new_session(response: Response, data: dict) -> None:
    """Create a new session and set cookie."""
    sid = str(uuid.uuid4())
    _sessions[sid] = data
    response.set_cookie("sid", sid, httponly=True, samesite="lax", max_age=3600)


def update_session(request: Request, data: dict) -> None:
    """Update the existing session in-place (no new cookie needed)."""
    sid = request.cookies.get("sid")
    if sid:
        _sessions[sid] = data


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home: theme select."""
    themes = []
    for theme_file in sorted(THEMES_DIR.glob("*.json")):
        theme = load_theme(theme_file.stem)
        themes.append({"id": theme["id"], "name": theme["name"]})

    template = env.get_template("home.html")
    return template.render(themes=themes)


@app.get("/theme/{theme_id}/start", response_class=HTMLResponse)
async def word_entry(theme_id: str, request: Request):
    """Word entry screen."""
    try:
        theme = load_theme(theme_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404)

    template = env.get_template("word_entry.html")
    return template.render(theme=theme, theme_id=theme_id)


@app.post("/theme/{theme_id}/start", response_class=HTMLResponse)
async def start_story(theme_id: str, request: Request):
    """Process word entry, initialize session, redirect to scene 1."""
    try:
        theme = load_theme(theme_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404)

    form = await request.form()

    inputs = {}
    for inp_field in theme["inputs"]:
        key = inp_field["key"]
        value = sanitize_input(form.get(key, ""), inp_field.get("max_len", 50))
        inputs[key] = value or inp_field["default"]

    session = {
        "theme_id": theme_id,
        "inputs": inputs,
        "choice_tags": [],
        "current_scene_id": 1,
    }

    response = Response(
        status_code=303,
        headers={"Location": f"/theme/{theme_id}/scene/1"},
    )
    new_session(response, session)
    return response


@app.get("/theme/{theme_id}/scene/{scene_id}", response_class=HTMLResponse)
async def story_scene(theme_id: str, scene_id: int, request: Request):
    """Display story scene with 2 choices."""
    try:
        theme = load_theme(theme_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404)

    session = get_session(request)
    if not session or session.get("theme_id") != theme_id:
        raise HTTPException(status_code=400, detail="Invalid session")

    scene = next((s for s in theme["scenes"] if s["scene_id"] == scene_id), None)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    interpolated_text = interpolate_text(scene["text"], session["inputs"], theme["inputs"])

    interpolated_choices = [
        {**choice, "text": interpolate_text(choice["text"], session["inputs"], theme["inputs"])}
        for choice in scene["choices"]
    ]

    template = env.get_template("story_scene.html")
    return template.render(
        theme=theme,
        theme_id=theme_id,
        scene=scene,
        scene_text=interpolated_text,
        choices=interpolated_choices,
        progress_scene=scene_id,
        session=session,
        show_co_read_guidance=True,
    )


@app.post("/theme/{theme_id}/scene/{scene_id}", response_class=HTMLResponse)
async def choice_selected(theme_id: str, scene_id: int, request: Request):
    """Process choice, append tag, redirect to next scene or ending."""
    try:
        theme = load_theme(theme_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404)

    session = get_session(request)
    if not session or session.get("theme_id") != theme_id:
        raise HTTPException(status_code=400, detail="Invalid session")

    scene = next((s for s in theme["scenes"] if s["scene_id"] == scene_id), None)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    form = await request.form()
    choice_id = form.get("choice_id")

    choice = next((c for c in scene["choices"] if c["choice_id"] == choice_id), None)
    if not choice:
        raise HTTPException(status_code=400, detail="Invalid choice")

    session["choice_tags"].append(choice["tag"])
    next_scene_id = choice["next_scene"]
    session["current_scene_id"] = next_scene_id
    update_session(request, session)

    if next_scene_id == "ending":
        location = f"/theme/{theme_id}/ending"
    else:
        location = f"/theme/{theme_id}/scene/{next_scene_id}"

    return Response(status_code=303, headers={"Location": location})


@app.get("/theme/{theme_id}/ending", response_class=HTMLResponse)
async def ending(theme_id: str, request: Request):
    """Display ending with reflections based on choice tags."""
    try:
        theme = load_theme(theme_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404)

    session = get_session(request)
    if not session or session.get("theme_id") != theme_id:
        raise HTTPException(status_code=400, detail="Invalid session")

    ending_data = theme["ending"]

    interpolated_base = interpolate_text(ending_data["base_text"], session["inputs"], theme["inputs"])

    selected_reflections = []
    for reflection in ending_data["reflections"]:
        if any(tag in session["choice_tags"] for tag in reflection["if_any_tags"]):
            selected_reflections.append(reflection["text"])
        if len(selected_reflections) >= 2:
            break

    interpolated_reflections = [
        interpolate_text(r, session["inputs"], theme["inputs"])
        for r in selected_reflections
    ]

    closing = random.choice(ending_data["closing_variants"])
    interpolated_closing = interpolate_text(closing, session["inputs"], theme["inputs"])

    template = env.get_template("ending.html")
    return template.render(
        theme=theme,
        theme_id=theme_id,
        base_text=interpolated_base,
        reflections=interpolated_reflections,
        closing=interpolated_closing,
        session=session,
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
