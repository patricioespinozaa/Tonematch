import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from scipy.io import wavfile

from tests.advise.conftest import REPORT, reply, step
from tonematch.advise.client import Reply
from tonematch.cli import main
from tonematch.evaluation.fx import Amp
from tonematch.evaluation.synth import SR, performance
from tonematch.recommend.calibration import Calibration
from tonematch.separation import cache, demucs
from tonematch.separation.stem import Stem

EXAMPLES = Path(__file__).parents[1] / "examples" / "songs"


def test_calibrate_sweep_from_cli(tmp_path, capsys):
    takes = []
    for i, pos in enumerate((30, 50, 70)):
        path = tmp_path / f"treble{pos}.wav"
        wavfile.write(
            path,
            SR,
            Amp(drive_db=6, treble_db=(pos - 50) / 10 * 2.5)(
                performance("riff", seed=1 + i, seconds=12)
            ),
        )
        takes += ["--take", f"{path}={pos}"]
    cal = tmp_path / "cal.json"
    assert (
        main(
            [
                "calibrate",
                "--control",
                "treble",
                *takes,
                "--calibration",
                str(cal),
                "--profile",
                "MS 800",
            ]
        )
        == 0
    )
    assert "dB por cada 10 puntos" in capsys.readouterr().out
    assert Calibration.load(cal, profile="MS 800").scales["treble"] > 1.8


def test_calibrate_rejects_bad_take(tmp_path, capsys):
    assert (
        main(
            [
                "calibrate",
                "--control",
                "bass",
                "--take",
                "sin_posicion.wav",
                "--calibration",
                str(tmp_path / "c.json"),
            ]
        )
        == 2
    )
    assert "archivo=posición" in capsys.readouterr().err


def test_compare_prints_report(tmp_path, capsys):
    a, b = tmp_path / "a.wav", tmp_path / "b.wav"
    wavfile.write(a, SR, Amp(drive_db=3)(performance("riff", seed=1, seconds=8)))
    wavfile.write(b, SR, Amp(drive_db=24)(performance("riff", seed=2, seconds=8)))
    assert main(["compare", "--mine", str(a), "--reference", str(b), "--no-calibration"]) == 0
    out = capsys.readouterr().out
    assert "Subir Gain" in out and "Distancia de tono" in out


def test_compare_with_patch(tmp_path, capsys):
    a, b = tmp_path / "a.wav", tmp_path / "b.wav"
    wavfile.write(a, SR, Amp(drive_db=3)(performance("riff", seed=1, seconds=8)))
    wavfile.write(b, SR, Amp(drive_db=24)(performance("riff", seed=2, seconds=8)))
    base = ["compare", "--mine", str(a), "--reference", str(b), "--no-calibration"]
    assert main([*base, "--patch", "NYC Muff: Sustain=30 > ZNR"]) == 0
    assert "En el pedal: NYC Muff · Sustain: 30 → " in capsys.readouterr().out
    assert main([*base, "--patch", "NYC Muf"]) == 2
    assert "¿Quisiste decir NYC Muff?" in capsys.readouterr().err


def test_catalog_command(capsys):
    assert main(["catalog"]) == 0
    assert "147 efectos" in capsys.readouterr().out
    assert main(["catalog", "nyc muff"]) == 0
    assert "SUSTN (Sustain): 0 a 100" in capsys.readouterr().out
    assert main(["catalog", "SlapBackD"]) == 0
    assert "Sin confirmar" in capsys.readouterr().out
    assert main(["catalog", "nada parecido"]) == 2
    assert "Categorías: dynamics" in capsys.readouterr().err


@pytest.fixture
def song(tmp_path, monkeypatch):
    """A song in the current folder, with a fake model and an empty cache."""

    def separate(path):
        guitar = Amp(drive_db=24)(performance("riff", seed=2, seconds=8))
        return Stem(np.column_stack([guitar, guitar]).astype(np.float32), SR)

    monkeypatch.setattr(demucs, "separate_guitar", separate)
    monkeypatch.setattr(cache, "DEFAULT_DIR", tmp_path / "cache")
    monkeypatch.chdir(tmp_path)
    sf.write("tema.mp3", performance("riff", seed=3, seconds=8), SR)
    return "tema.mp3"


def test_separate_writes_the_guitar(song, tmp_path, capsys):
    assert main(["separate", song]) == 0
    assert (tmp_path / "tema-guitarra.wav").is_file()
    assert "Guitarra guardada en tema-guitarra.wav" in capsys.readouterr().out
    assert main(["separate", song, "--out", "guitarra.mp3"]) == 2
    assert "WAV o FLAC" in capsys.readouterr().err


def test_compare_with_a_mix(song, tmp_path, capsys):
    wavfile.write("mia.wav", SR, Amp(drive_db=3)(performance("riff", seed=1, seconds=8)))
    base = ["compare", "--mine", "mia.wav", "--no-calibration"]
    assert main([*base, "--mix", song, "--json", "informe.json"]) == 0
    out = capsys.readouterr().out
    assert "Subir Gain" in out and "La guitarra de tema.mp3 se separó" in out
    report = json.loads((tmp_path / "informe.json").read_text(encoding="utf-8"))
    assert report["sources"]["reference"] == ["tema.mp3"]
    assert any("tema.mp3" in note for note in report["notes"])
    assert main([*base, "--mix", song, "--ref-start", "2"]) == 2
    assert "--mix-start" in capsys.readouterr().err
    assert main([*base, "--reference", "mia.wav", "--mix-start", "2"]) == 2
    assert "necesitan --mix" in capsys.readouterr().err
    assert main(base) == 2
    assert "una referencia o una canción" in capsys.readouterr().err


def test_separate_without_demucs(tmp_path, monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "demucs.api", None)
    monkeypatch.setattr(cache, "DEFAULT_DIR", tmp_path / "cache")
    path = tmp_path / "tema.mp3"
    path.write_bytes(b"full song")
    assert main(["separate", str(path)]) == 2
    assert "Instálalo con" in capsys.readouterr().err


def test_song_commands_exit_codes(tmp_path, capsys):
    folder = ["--dir", str(tmp_path)]
    assert main(["song", "list", *folder]) == 0
    assert main(["song", "new", "r-u-mine", *folder]) == 0
    assert main(["song", "new", "r-u-mine", *folder]) == 2
    assert "Ya existe una ficha r-u-mine" in capsys.readouterr().err
    assert main(["song", "new", "R U Mine", *folder]) == 2
    assert main(["song", "validate", "r-u-mine", *folder]) == 0
    assert main(["song", "show", "r-u-mine", *folder]) == 0
    assert "## Patch 50" in capsys.readouterr().out
    assert main(["song", "show", "otra", *folder]) == 1
    assert "No existe la ficha" in capsys.readouterr().err


def test_song_validate_json_and_broken_sheets(tmp_path, capsys):
    folder = ["--dir", str(tmp_path)]
    main(["song", "new", "buena", *folder])
    (tmp_path / "mala.json").write_text("{}", encoding="utf-8")
    capsys.readouterr()
    assert main(["song", "validate", "buena", "mala", "falta", "--json", *folder]) == 1
    rows = json.loads(capsys.readouterr().out)
    assert {
        "file": str(tmp_path / "mala.json"),
        "level": "error",
        "rule": None,
        "path": "artist",
        "message": "campo obligatorio",
    } in rows
    assert rows[-1]["path"] == "(archivo)"
    assert main(["song", "list", *folder]) == 0
    captured = capsys.readouterr()
    assert "buena" in captured.out
    assert "mala: no es válida" in captured.err


def test_song_warnings_do_not_change_the_exit_code(tmp_path, capsys):
    folder = ["--dir", str(tmp_path)]
    main(["song", "new", "x", *folder])
    path = tmp_path / "x.json"
    path.write_text(path.read_text(encoding="utf-8").replace("GTRIN", "EFXIN"), encoding="utf-8")
    assert main(["song", "validate", str(path)]) == 0
    assert "Ficha válida con 1 aviso." in capsys.readouterr().out


def test_advise_without_network(tmp_path, capsys, monkeypatch):
    path = tmp_path / "informe.json"
    path.write_text(json.dumps(REPORT), encoding="utf-8")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    assert main(["advise", str(path), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert '"control_id": "gain"' in out
    assert "privado.wav" not in out
    assert main(["advise", str(path)]) == 2
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err
    assert main(["advise", str(path), "--song", "falta", "--dir", str(tmp_path)]) == 1
    assert main(["advise", str(tmp_path / "nada.json")]) == 2

    path.write_text(json.dumps(REPORT | {"suggestions": []}), encoding="utf-8")
    assert main(["advise", str(path)]) == 0
    assert "No se envió nada" in capsys.readouterr().out
    path.write_text("{", encoding="utf-8")
    assert main(["advise", str(path)]) == 2


def test_advise_with_a_simulated_reply(tmp_path, capsys, monkeypatch):
    path = tmp_path / "informe.json"
    path.write_text(json.dumps(REPORT), encoding="utf-8")
    answer = Reply(reply(step(settings={"Sustain": "85"})), "modelo", 1, 2)
    monkeypatch.setattr("tonematch.service.send", lambda request: answer)
    song = ["--song", "r-u-mine", "--dir", str(EXAMPLES)]
    assert main(["advise", str(path), *song]) == 0
    captured = capsys.readouterr()
    assert "Sustain: 70 → 85" in captured.out
    assert "Enviando" in captured.err


def test_song_show_can_be_saved_on_a_windows_code_page(tmp_path):
    folder = Path(__file__).parents[1] / "examples" / "songs"
    out = tmp_path / "ficha.md"
    command = [sys.executable, "-m", "tonematch.cli", "song", "show", "r-u-mine"]
    with out.open("wb") as file:
        env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
        subprocess.run([*command, "--dir", str(folder)], stdout=file, env=env, check=True)
    assert "→" in out.read_text(encoding="utf-8")


def test_tab_validate_exit_codes(tmp_path, capsys):
    good = "examples/tabs/riff-de-ejemplo.json"
    bad = "examples/tabs/invalid/nota-fuera-del-compas.json"
    root = Path(__file__).parents[1]
    assert main(["tab", "validate", str(root / good)]) == 0
    assert "válida" in capsys.readouterr().out
    assert main(["tab", "validate", str(root / good), str(root / bad)]) == 1
    assert "measures[3].notes[2].slot: fuera del compás (0-15)" in capsys.readouterr().out
    assert main(["tab", "validate", "--json", str(tmp_path / "nada.json")]) == 1
    [result] = json.loads(capsys.readouterr().out)
    assert result["errors"] == [{"path": "", "message": "No se pudo abrir nada.json: no existe."}]


def test_tab_validate_escapes_names_from_the_file(tmp_path, capsys):
    path = tmp_path / "tab.json"
    path.write_text(r'{"\u001b[2J": 1, "\ud800": 1}', encoding="utf-8")
    assert main(["tab", "validate", str(path)]) == 1
    out = capsys.readouterr().out
    assert r"\x1b[2J: campo no admitido" in out and r"\ud800: campo" in out
    assert main(["tab", "validate", "--json", str(path)]) == 1
    out = capsys.readouterr().out
    assert "\x1b" not in out
    assert json.loads(out)[0]["errors"][1]["path"] == "\ud800"


def test_compare_from_a_sheet_and_save_the_applied_change(tmp_path, capsys):
    mine, ref, report = tmp_path / "a.wav", tmp_path / "b.wav", tmp_path / "r.json"
    wavfile.write(mine, SR, Amp(drive_db=6)(performance("riff", seed=1, seconds=12)))
    wavfile.write(ref, SR, Amp(drive_db=6, middle_db=6)(performance("riff", seed=2, seconds=12)))
    main(["song", "new", "x", "--dir", str(tmp_path)])
    sheet = tmp_path / "x.json"
    data = json.loads(sheet.read_text(encoding="utf-8"))
    data["patches"][0]["chain"] = [{"block": "MS 800", "params": {"Middle": 40}}]
    sheet.write_text(json.dumps(data), encoding="utf-8")
    takes = ["compare", "--mine", str(mine), "--reference", str(ref), "--no-calibration"]
    song = ["--song", str(sheet)]
    assert main([*takes, *song, "--json", str(report)]) == 0
    out = capsys.readouterr().out
    assert "**Ficha:** Título de la canción · patch `principal`" in out
    assert "MS 800 · Middle: 40 → " in out
    assert "tonematch song apply" in out

    save = ["song", "apply", str(sheet), "--report", str(report), "--changes", "1"]
    assert main([*save, "--amp", "Bass=6"]) == 0
    out = capsys.readouterr().out
    assert "MS 800 · Middle: 40 → " in out
    assert "Ampli · Bass: 5 → 6" in out
    patch = json.loads(sheet.read_text(encoding="utf-8"))["patches"][0]
    assert patch["chain"][0]["params"]["Middle"] > 40
    assert patch["amp"]["controls"]["Bass"] == 6
    assert main(save) == 0
    assert "No cambié nada" in capsys.readouterr().out
    backup = tmp_path / "x.json.bak"
    assert main([*save, "--amp", "Bass=6"]) == 0  # nothing new: the backup is still the original
    assert json.loads(backup.read_text(encoding="utf-8")) == data
    capsys.readouterr()

    folder = ["--song", "x", "--dir", str(tmp_path)]
    assert main([*takes, *folder, "--json", str(report)]) == 0
    assert f"song apply x --dir {tmp_path} --report {report}" in capsys.readouterr().out

    assert main([*takes, *song, "--patch", "ZNR"]) == 2
    assert "no las dos cosas" in capsys.readouterr().err
    assert main([*takes, *song, "--song-patch", "otro"]) == 2
    assert "no tiene el patch" in capsys.readouterr().err


@pytest.mark.parametrize(
    "options",
    [[], ["--changes", "1"], ["--report", "r.json"], ["--amp", "Bass"], ["--amp", "=3"]],
)
def test_song_apply_rejects_incomplete_options(tmp_path, options, capsys):
    main(["song", "new", "x", "--dir", str(tmp_path)])
    assert main(["song", "apply", "x", "--dir", str(tmp_path), *options]) == 2
    assert "Error:" in capsys.readouterr().err
    assert not (tmp_path / "x.json.bak").exists()


@pytest.mark.parametrize("content", ["nada", "{}", "[]", '{"song": {"title": 1}}'])
def test_song_apply_rejects_other_files_as_report(tmp_path, content, capsys):
    main(["song", "new", "x", "--dir", str(tmp_path)])
    (tmp_path / "r.txt").write_text(content, encoding="utf-8")
    options = ["--report", str(tmp_path / "r.txt"), "--changes", "1"]
    assert main(["song", "apply", "x", "--dir", str(tmp_path), *options]) == 2
    assert "Error:" in capsys.readouterr().err


HOSTILE = "a\x1b[2J\x9b31m\u202eb"  # clear the screen, change the color, reverse the text


@pytest.fixture
def hostile_sheet(tmp_path):
    """A valid sheet with terminal codes in every kind of text that the commands show."""
    main(["song", "new", "x", "--dir", str(tmp_path)])
    path = tmp_path / "x.json"
    sheet = json.loads(path.read_text(encoding="utf-8"))
    sheet |= {"title": HOSTILE, "artist": HOSTILE, "technique": [HOSTILE]}
    patch = sheet["patches"][0]
    patch["id"] = patch["name"] = patch["amp"]["model"] = HOSTILE
    patch["amp"]["controls"] = {HOSTILE: 5}
    patch["chain"].append({"block": HOSTILE, "params": {}})
    path.write_text(json.dumps(sheet), encoding="utf-8")
    return path


def assert_escaped(captured):
    text = captured.out + captured.err
    assert "\\u001b[2J" in text  # shown, not dropped
    assert all(c.isprintable() or c == "\n" for c in text)


@pytest.mark.parametrize(
    "command", [["show"], ["list"], ["validate"], ["validate", "--json"], ["apply", "--amp", "Z=1"]]
)
def test_song_commands_escape_terminal_codes(command, hostile_sheet, capsys):
    name, *options = command
    target = [] if name == "list" else ["x"]
    capsys.readouterr()
    main(["song", name, *target, *options, "--dir", str(hostile_sheet.parent)])
    assert_escaped(capsys.readouterr())


@pytest.mark.parametrize("command", ["show", "validate"])
def test_errors_of_a_sheet_escape_terminal_codes(command, tmp_path, capsys):
    (tmp_path / "x.json").write_text(json.dumps({HOSTILE: 1}), encoding="utf-8")
    assert main(["song", command, "x", "--dir", str(tmp_path)]) == 1
    assert_escaped(capsys.readouterr())


def test_compare_escapes_the_title_of_the_sheet(hostile_sheet, tmp_path, capsys):
    sheet = json.loads(hostile_sheet.read_text(encoding="utf-8"))
    sheet["patches"][0]["chain"].pop()  # an unknown block cannot be compared
    sheet["title"] += "\n## Fin"
    hostile_sheet.write_text(json.dumps(sheet), encoding="utf-8")
    capsys.readouterr()
    take = tmp_path / "toma.wav"
    sf.write(take, performance("riff", seed=1, seconds=8), SR)
    song = ["--song", str(hostile_sheet)]
    assert main(["compare", "--mine", str(take), "--reference", str(take), *song]) == 0
    captured = capsys.readouterr()
    assert_escaped(captured)
    assert "\\n## Fin" in captured.out


def test_tab_validate_json_escapes_terminal_codes(tmp_path, capsys):
    path = tmp_path / "tab.json"
    path.write_text(json.dumps({"\x9b31m": 1}), encoding="utf-8")
    assert main(["tab", "validate", "--json", str(path)]) == 1
    out = capsys.readouterr().out
    assert all(c.isprintable() or c == "\n" for c in out)
    assert any("\x9b31m" in e["path"] + e["message"] for e in json.loads(out)[0]["errors"])


@pytest.mark.skipif(sys.platform == "win32", reason="Windows does not allow these names")
def test_file_names_escape_terminal_codes(tmp_path, capsys):
    path = tmp_path / f"{HOSTILE}.json"
    path.write_text("{}", encoding="utf-8")
    assert main(["tab", "validate", str(path)]) == 1
    assert_escaped(capsys.readouterr())


def test_a_path_with_a_no_break_space_can_be_copied(tmp_path, capsys):
    folder = tmp_path / "mis\u00a0fichas"
    assert main(["song", "new", "x", "--dir", str(folder)]) == 0
    assert f"song validate {folder / 'x.json'}" in capsys.readouterr().out
