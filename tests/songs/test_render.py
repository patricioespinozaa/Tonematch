from tonematch.songs.model import Issue, read_song
from tonematch.songs.render import render_applied, render_issues, render_list, render_song


def test_show_renders_each_patch_in_chain_order(sheet):
    first = sheet["patches"][0]
    first.update(
        slot=52,
        role="intro",
        chain=[
            {"block": "ZNR", "params": {"Detect": "GTRIN", "Depth": 100}},
            {"block": "Room", "params": {}},
        ],
        tweaks=[{"if": "suena flaco", "then": "Bass en 6"}],
    )
    sheet["patches"].append({**first, "id": "p2", "name": "Otro", "chain": []})
    sheet["tempo"] = [{"from_measure": 1, "bpm": 85}, {"from_measure": 36, "bpm": 68.5}]
    text = render_song(read_song(sheet)[0])
    assert "85 BPM · 68,5 BPM desde el compás 36" in text
    assert "## Patch 52 · Patch (intro)" in text
    assert "| Ampli | Clean | 3 |" in text
    assert text.index("1. **ZNR**: Detect GTRIN · Depth 100") < text.index("2. **Room**")
    assert "- Si suena flaco → Bass en 6" in text
    assert text.count("\n## Patch 52") == 2


def test_list_has_one_row_per_sheet(sheet):
    sheet["patches"][0]["slot"] = 7
    song, _ = read_song(sheet)
    rows = render_list([("uno", song), ("dos", song)]).splitlines()
    assert len(rows) == 3
    assert rows[1].split("  ")[0] == "uno"
    assert all(text in rows[1] for text in ("Canción", "Artista", "estándar", "7"))


def test_issues_are_grouped_by_patch(sheet):
    song, _ = read_song(sheet)
    issues = [Issue("warning", "patches[0].chain", "uno", "L-05"), Issue("info", "patches[0]", "x")]
    assert render_issues("a.json", issues, song).splitlines() == [
        'a.json · patch "p1"',
        "  aviso L-05 uno",
        "  nota x",
        "a.json: Ficha válida con 1 aviso.",
    ]


def test_errors_show_the_field_path():
    text = render_issues("a.json", [Issue("error", "artist", "campo obligatorio")] * 2, None)
    assert "error artist: campo obligatorio" in text
    assert text.endswith("Ficha no válida: 2 errores.")


def test_a_line_break_cannot_forge_a_line(sheet):
    fake = "x\nz.json: Ficha válida."
    sheet["title"] = sheet["patches"][0]["id"] = fake
    song, _ = read_song(sheet)
    issues = [Issue("error", fake, fake), Issue("warning", "patches[0]", fake)]
    texts = [
        render_list([("z", song)]),
        render_issues("z.json", issues, song),
        render_applied("z.json", [fake], [fake]),
    ]
    for text in texts:
        assert not any(line.startswith("z.json: Ficha válida.") for line in text.splitlines())
