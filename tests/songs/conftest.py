import copy

import pytest

SHEET = {
    "song_version": "1.0",
    "title": "Canción",
    "artist": "Artista",
    "tuning": ["E", "A", "D", "G", "B", "E"],
    "patches": [
        {
            "id": "p1",
            "name": "Patch",
            "amp": {"model": "Ampli", "channel": "Clean", "controls": {"Gain": 3}},
            "chain": [],
        }
    ],
}


@pytest.fixture
def sheet():
    """Minimum valid sheet, free to change."""
    return copy.deepcopy(SHEET)
