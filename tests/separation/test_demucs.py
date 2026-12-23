"""The Demucs adapter against a fake `demucs.api`: CI does not install PyTorch."""

import subprocess
import sys
import types

import numpy as np
import pytest

from tonematch.separation import demucs
from tonematch.separation.stem import SeparationError


class Tensor:
    """The two things that the adapter asks of a PyTorch tensor."""

    def __init__(self, data):
        self.data = data

    def cpu(self):
        return self.data


@pytest.fixture
def api(monkeypatch):
    module = types.ModuleType("demucs.api")

    class LoadAudioError(Exception):
        pass

    class Separator:
        samplerate = 44_100

        def __init__(self, **options):
            module.options = options

        def separate_audio_file(self, path):
            guitar = np.array([[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]])  # channels first
            return None, {"guitar": Tensor(guitar), "bass": Tensor(guitar * 0)}

    module.LoadAudioError, module.Separator = LoadAudioError, Separator
    monkeypatch.setitem(sys.modules, "demucs", types.ModuleType("demucs"))
    monkeypatch.setitem(sys.modules, "demucs.api", module)
    return module


def test_returns_the_guitar_with_channels_last(api, tmp_path):
    stem = demucs.separate_guitar(tmp_path / "tema.mp3")
    assert stem.samples.shape == (3, 2) and stem.samples.dtype == np.float32
    np.testing.assert_allclose(stem.samples[:, 1], [0.4, 0.5, 0.6])
    assert api.options["model"] == "htdemucs_6s"
    assert api.options["shifts"] == 0  # repeatable


def test_missing_demucs_says_how_to_install_it(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "demucs.api", None)  # makes the import fail
    with pytest.raises(SeparationError, match=r'pip install -e "\.\[separate\]"'):
        demucs.separate_guitar(tmp_path / "tema.mp3")


@pytest.mark.parametrize(
    "error", [OSError("c10.dll"), ImportError("numpy ABI"), ModuleNotFoundError(name="torch")]
)
def test_broken_installation(monkeypatch, tmp_path, error):
    class Broken(types.ModuleType):
        def __getattr__(self, name):
            raise error

    monkeypatch.setitem(sys.modules, "demucs", types.ModuleType("demucs"))
    monkeypatch.setitem(sys.modules, "demucs.api", Broken("demucs.api"))
    with pytest.raises(SeparationError, match="no se puede cargar"):
        demucs.separate_guitar(tmp_path / "tema.mp3")


def test_model_that_cannot_be_downloaded(api, monkeypatch, tmp_path):
    def offline(**options):
        raise OSError("no network")

    monkeypatch.setattr(api, "Separator", offline)
    with pytest.raises(SeparationError, match="conexión a internet"):
        demucs.separate_guitar(tmp_path / "tema.mp3")


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (None, "no se pudo leer la canción"),
        (RuntimeError, "falló la separación"),
        (IndexError, "falló"),
    ],
)
def test_song_that_cannot_be_separated(api, monkeypatch, tmp_path, error, message):
    def fail(self, path):
        raise (error or api.LoadAudioError)("reason")

    monkeypatch.setattr(api.Separator, "separate_audio_file", fail)
    with pytest.raises(SeparationError, match=f"tema.mp3: {message}"):
        demucs.separate_guitar(tmp_path / "tema.mp3")


def test_song_with_invalid_samples(api, monkeypatch, tmp_path):
    stems = {"guitar": Tensor(np.full((2, 3), np.nan))}
    monkeypatch.setattr(api.Separator, "separate_audio_file", lambda self, path: (None, stems))
    with pytest.raises(SeparationError, match="muestras no válidas"):
        demucs.separate_guitar(tmp_path / "tema.mp3")


def test_importing_the_cli_does_not_import_demucs():
    code = "import sys, tonematch.cli; sys.exit('demucs' in sys.modules or 'torch' in sys.modules)"
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0
