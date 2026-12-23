"""Reports, sheets and replies to test the advice without the network."""

import copy
import json

import pytest

from tonematch.advise.request import build_request
from tonematch.catalog.loader import load_catalog
from tonematch.service import validate_song

REPORT = {
    "report_version": "0.5",
    "sources": {"mine": "/home/ana/privado.wav", "reference": ["cancion-secreta.wav"]},
    "song": {"file": "ficha-privada.json", "title": "T", "artist": "A", "patch": "main"},
    "summary": {"distance_db": 4.2},
    "warnings": ["Aviso de prueba."],
    "notes": [],
    "mine": {"duration_s": 20.0},
    "diff": {"crest_db": -6.0},
    "character": {},
    "effects": {},
    "calibration": {"profile": "ampli de Ana"},
    "device": {
        "name": "Zoom G1X Four",
        "patch": [
            {"block": "NYC Muff", "params": {"SUSTN": 70, "Tone": 58}},
            {"block": "ZNR", "params": {"DETCT": "GTRIN"}},
        ],
    },
    "suggestions": [
        {"control_id": "gain", "action": "subir", "knob_delta": 20},
        {"control_id": "reverb", "action": "subir", "value": "decay ≈ 1,9 s"},
    ],
}

SHEET = {
    "song_version": "1.0",
    "title": "Canción",
    "artist": "Artista",
    "tuning": ["E", "A", "D", "G", "B", "E"],
    "sources": [{"url": "https://example.com/privado"}],
    "patches": [
        {
            "id": "riff",
            "name": "Riff",
            "amp": {"model": "Ampli", "channel": "Clean", "controls": {"Gain": 3, "Bass": 5}},
            "chain": [{"block": "NYC Muff", "params": {"Sustain": 40}}],
        }
    ],
}


@pytest.fixture
def report():
    return copy.deepcopy(REPORT)


@pytest.fixture
def sheet():
    return copy.deepcopy(SHEET)


@pytest.fixture
def catalog():
    return load_catalog()


@pytest.fixture
def song(sheet):
    return validate_song(sheet).song


@pytest.fixture
def request_(report, catalog):
    return build_request(report, catalog)


def step(action="set", block="NYC Muff", settings=None, **changes):
    """One step of a reply. `settings` is a dictionary name -> value."""
    base = {
        "action": action,
        "block": block,
        "new_block": None,
        "after": None,
        "settings": [{"param": k, "value": v} for k, v in (settings or {}).items()],
        "based_on": ["gain"],
        "why": "Porque sí.",
    }
    return base | changes


def reply(*steps):
    return {"summary": "Resumen.", "steps": list(steps), "cautions": ["Cuidado."]}


def api_message(data, stop_reason="end_turn"):
    """The body of a Messages API response that carries `data`."""
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-6",
        "content": [
            {"type": "thinking", "thinking": "", "signature": "x"},
            {"type": "text", "text": data if isinstance(data, str) else json.dumps(data)},
        ],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {
            "input_tokens": 100,
            "cache_creation_input_tokens": 20,
            "cache_read_input_tokens": 3,
            "output_tokens": 50,
        },
    }
