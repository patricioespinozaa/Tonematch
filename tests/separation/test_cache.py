import numpy as np
import pytest
import soundfile as sf

from tests.conftest import SR, guitar_like
from tonematch.separation import cache
from tonematch.separation.stem import SeparationError, Stem


class FakeModel:
    """Returns a synthetic guitar and counts how many times it runs."""

    def __init__(self, gain: float = 1.0):
        self.calls = 0
        self.gain = gain

    def __call__(self, song):
        self.calls += 1
        guitar = guitar_like() * self.gain
        return Stem(np.column_stack([guitar, guitar]), SR)


@pytest.fixture
def song(tmp_path):
    path = tmp_path / "tema.mp3"
    path.write_bytes(b"content of the song")
    return path


def test_second_run_reuses_the_entry_even_if_renamed(song, tmp_path):
    model, folder = FakeModel(), tmp_path / "cache"
    first = cache.get_or_separate(song, "m", model, folder)
    renamed = song.rename(tmp_path / "otro nombre.mp3")
    assert cache.get_or_separate(renamed, "m", model, folder) == first
    assert model.calls == 1
    samples, sample_rate = sf.read(first)
    assert samples.shape == (2 * SR, 2) and sample_rate == SR


def test_other_content_or_model_is_another_entry(song, tmp_path):
    model, folder = FakeModel(), tmp_path / "cache"
    first = cache.get_or_separate(song, "m", model, folder)
    assert cache.get_or_separate(song, "m2", model, folder) != first
    song.write_bytes(b"another song with the same name")
    assert cache.get_or_separate(song, "m", model, folder) != first
    assert model.calls == 3


def test_failed_write_leaves_no_entry(song, tmp_path, monkeypatch):
    def half_written(path, stem):
        path.write_bytes(b"half")
        raise RuntimeError("disk full")

    model, folder = FakeModel(), tmp_path / "cache"
    with monkeypatch.context() as patch:
        patch.setattr(cache, "write_audio", half_written)
        with pytest.raises(SeparationError, match="No se pudo guardar"):
            cache.get_or_separate(song, "m", model, folder)
    assert list(folder.iterdir()) == []
    assert cache.get_or_separate(song, "m", model, folder).is_file()


@pytest.mark.parametrize("kept", [0.0, 0.1, 0.5, 0.99])
def test_damaged_entry_is_separated_again(song, tmp_path, kept):
    model, folder = FakeModel(), tmp_path / "cache"
    entry = cache.get_or_separate(song, "m", model, folder)
    data = entry.read_bytes()
    entry.write_bytes(data[: int(len(data) * kept)])
    assert cache.get_or_separate(song, "m", model, folder) == entry
    assert model.calls == 2 and sf.info(entry).frames == 2 * SR


def test_guitar_cut_without_an_error_is_not_stored(song, tmp_path, monkeypatch):
    write = cache.write_audio

    def cut(path, stem):
        write(path, stem)
        path.write_bytes(path.read_bytes()[:-2000])

    monkeypatch.setattr(cache, "write_audio", cut)
    with pytest.raises(SeparationError, match="incompleto"):
        cache.get_or_separate(song, "m", FakeModel(), tmp_path / "cache")
    assert list((tmp_path / "cache").iterdir()) == []


def test_peaks_over_full_scale_are_lowered_not_clipped(song, tmp_path):
    entry = cache.get_or_separate(song, "m", FakeModel(gain=4.0), tmp_path / "cache")
    samples, _ = sf.read(entry)
    expected = guitar_like() / np.abs(guitar_like()).max()
    np.testing.assert_allclose(samples[:, 0], expected, atol=1e-5)


def test_missing_song(tmp_path):
    with pytest.raises(SeparationError, match="No existe el archivo"):
        cache.get_or_separate(tmp_path / "nada.mp3", "m", FakeModel(), tmp_path)


def test_export_converts_to_the_requested_format(song, tmp_path):
    entry = cache.get_or_separate(song, "m", FakeModel(), tmp_path / "cache")
    cache.export(entry, tmp_path / "guitarra.wav")
    assert sf.info(tmp_path / "guitarra.wav").format == "WAV"
    with pytest.raises(SeparationError, match="No se pudo guardar"):
        cache.export(entry, tmp_path / "no existe" / "guitarra.wav")
