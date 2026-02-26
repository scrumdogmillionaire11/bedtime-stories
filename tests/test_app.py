"""
End-to-end route tests using FastAPI TestClient.
Covers: home, word entry, all 3 scenes, ending, session, validator.
"""

import json
import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# Home
# ---------------------------------------------------------------------------

def test_home_renders():
    r = client.get("/")
    assert r.status_code == 200
    assert "Tonight&#39;s Story" in r.text or "Tonight's Story" in r.text


def test_home_lists_forest_theme():
    r = client.get("/")
    assert r.status_code == 200
    assert "Forest" in r.text


def test_unknown_theme_returns_404():
    r = client.get("/theme/does-not-exist/start")
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# Word entry
# ---------------------------------------------------------------------------

def test_word_entry_renders():
    r = client.get("/theme/forest/start")
    assert r.status_code == 200
    assert "Start Story" in r.text


def test_word_entry_shows_inputs():
    r = client.get("/theme/forest/start")
    assert "character_name" in r.text
    assert "friend_name" in r.text


# ---------------------------------------------------------------------------
# Full story flow — forest theme
# ---------------------------------------------------------------------------

@pytest.fixture
def story_session():
    """POST word entry, return a client that has a valid session cookie."""
    r = client.post(
        "/theme/forest/start",
        data={"character_name": "Pip", "color": "blue", "friend_name": "Owl", "power": ""},
        follow_redirects=True,
    )
    assert r.status_code == 200
    return r


def test_scene_1_renders(story_session):
    assert "Pip" in story_session.text
    assert "Owl" in story_session.text


def test_scene_1_has_two_choices(story_session):
    text = story_session.text
    assert text.count('class="choice-button"') == 2


def test_scene_1_progress_dot(story_session):
    assert "•" in story_session.text


def test_scene_1_co_read_guidance(story_session):
    assert "Read slowly" in story_session.text


def test_full_flow_choice_1a_through_ending():
    """Walk all 3 scenes via choice 'a' each time and reach ending."""
    # Start story
    r = client.post(
        "/theme/forest/start",
        data={"character_name": "Sam", "color": "green", "friend_name": "Fox", "power": ""},
        follow_redirects=True,
    )
    assert r.status_code == 200
    assert "Sam" in r.text  # scene 1

    # Scene 1 — choice 1a
    r = client.post(
        "/theme/forest/scene/1",
        data={"choice_id": "1a"},
        follow_redirects=True,
    )
    assert r.status_code == 200  # scene 2

    # Scene 2 — choice 2a
    r = client.post(
        "/theme/forest/scene/2",
        data={"choice_id": "2a"},
        follow_redirects=True,
    )
    assert r.status_code == 200  # scene 3

    # Scene 3 — choice 3a leads to ending
    r = client.post(
        "/theme/forest/scene/3",
        data={"choice_id": "3a"},
        follow_redirects=True,
    )
    assert r.status_code == 200
    assert "The End" in r.text


def test_full_flow_choice_b_path():
    """Walk all 3 scenes via choice 'b' each time and reach ending."""
    client.post(
        "/theme/forest/start",
        data={"character_name": "Jo", "color": "red", "friend_name": "Bear", "power": ""},
        follow_redirects=True,
    )
    client.post("/theme/forest/scene/1", data={"choice_id": "1b"}, follow_redirects=True)
    client.post("/theme/forest/scene/2", data={"choice_id": "2b"}, follow_redirects=True)
    r = client.post("/theme/forest/scene/3", data={"choice_id": "3b"}, follow_redirects=True)
    assert r.status_code == 200
    assert "The End" in r.text


def test_ending_contains_replay_button():
    client.post(
        "/theme/forest/start",
        data={"character_name": "Lee", "color": "pink", "friend_name": "Cat", "power": ""},
        follow_redirects=True,
    )
    client.post("/theme/forest/scene/1", data={"choice_id": "1a"}, follow_redirects=True)
    client.post("/theme/forest/scene/2", data={"choice_id": "2a"}, follow_redirects=True)
    r = client.post("/theme/forest/scene/3", data={"choice_id": "3a"}, follow_redirects=True)
    assert "Read Again" in r.text
    assert "Pick New Theme" in r.text


# ---------------------------------------------------------------------------
# Session guard
# ---------------------------------------------------------------------------

def test_scene_without_session_returns_400():
    # Use a fresh client with no cookies
    fresh = TestClient(app)
    r = fresh.get("/theme/forest/scene/1")
    assert r.status_code == 400


def test_ending_without_session_returns_400():
    fresh = TestClient(app)
    r = fresh.get("/theme/forest/ending")
    assert r.status_code == 400


def test_invalid_choice_returns_400():
    client.post(
        "/theme/forest/start",
        data={"character_name": "X", "color": "X", "friend_name": "X", "power": ""},
        follow_redirects=True,
    )
    r = client.post(
        "/theme/forest/scene/1",
        data={"choice_id": "BOGUS"},
        follow_redirects=True,
    )
    assert r.status_code == 400


# ---------------------------------------------------------------------------
# Input sanitization
# ---------------------------------------------------------------------------

def test_defaults_used_for_empty_optional():
    r = client.post(
        "/theme/forest/start",
        data={"character_name": "Kit", "color": "blue", "friend_name": "Fern", "power": ""},
        follow_redirects=True,
    )
    assert r.status_code == 200


def test_long_name_is_truncated():
    long_name = "A" * 100
    r = client.post(
        "/theme/forest/start",
        data={"character_name": long_name, "color": "blue", "friend_name": "Fern", "power": ""},
        follow_redirects=True,
    )
    # Should not error; name truncated to max_len=20
    assert r.status_code == 200
    assert "A" * 21 not in r.text


# ---------------------------------------------------------------------------
# Validator
# ---------------------------------------------------------------------------

def test_validator_passes_forest(tmp_path):
    import sys, importlib
    sys.path.insert(0, str(tmp_path.parent.parent))
    from validators.validate_theme import validate_theme
    from pathlib import Path
    result = validate_theme(Path("themes/forest.json"))
    assert result["valid"] is True
    assert result["errors"] == []


def test_validator_rejects_missing_scenes(tmp_path):
    from validators.validate_theme import validate_theme
    bad = {
        "id": "bad", "name": "Bad", "description": "x", "age_band": "3-5",
        "inputs": [{"key": "k", "default": "v"}],
        "scenes": [],
        "ending": {"base_text": "x", "reflections": [], "closing_variants": ["x"]}
    }
    p = tmp_path / "bad.json"
    p.write_text(json.dumps(bad))
    result = validate_theme(p)
    assert result["valid"] is False
    assert any("3 scenes" in e for e in result["errors"])


def test_validator_rejects_shame_language(tmp_path):
    from validators.validate_theme import validate_theme
    import copy, json as _json
    with open("themes/forest.json") as f:
        theme = _json.load(f)
    theme["scenes"][0]["text"] = "You did something wrong today."
    p = tmp_path / "shame.json"
    p.write_text(_json.dumps(theme))
    result = validate_theme(p)
    assert result["valid"] is False
    assert any("shame" in e for e in result["errors"])
