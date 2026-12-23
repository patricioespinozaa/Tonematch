import json
from pathlib import Path

from scipy.io import wavfile

from tonematch.cli import main
from tonematch.evaluation.fx import Amp
from tonematch.evaluation.synth import SR, performance
from tonematch.recommend.calibration import Calibration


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
