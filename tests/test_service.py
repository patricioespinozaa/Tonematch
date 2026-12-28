import functools

import numpy as np
import pytest
import soundfile as sf
from scipy.io import wavfile
from scipy.signal import butter, lfilter

from tonematch.analysis.features import analyze
from tonematch.audio.io import AudioLoadError, resample
from tonematch.catalog.loader import load_catalog
from tonematch.catalog.patch import PatchBlock
from tonematch.evaluation.fx import Amp
from tonematch.evaluation.synth import SR, performance
from tonematch.recommend.calibration import Calibration
from tonematch.report import REPORT_VERSION, to_dict, to_json, to_markdown
from tonematch.separation import demucs
from tonematch.separation.stem import SeparationError, Stem
from tonematch.service import (
    LIVE_WINDOW_S,
    LearnInput,
    Segment,
    SongStart,
    Target,
    compare_arrays,
    compare_live,
    export_guitar,
    prepare_advice,
    run_comparison,
)


def test_run_comparison_with_files_and_segment(tmp_path):
    mine, ref = tmp_path / "mia.wav", tmp_path / "ref.wav"
    wavfile.write(mine, SR, Amp(drive_db=6)(performance("riff", seed=1, seconds=12)))
    wavfile.write(ref, SR, Amp(drive_db=6, middle_db=6)(performance("riff", seed=2, seconds=12)))
    result = run_comparison(mine, [ref], mine_segment=Segment(0.0, 11.5))
    assert result.mine.duration_s == pytest.approx(11.5, abs=0.01)
    assert [(s.control_id, s.action) for s in result.suggestions][:1] == [("middle", "subir")]

    report = to_dict(result, {"mine": "mia.wav", "reference": ["ref.wav"]})
    assert report["report_version"] == REPORT_VERSION == "0.5"
    assert len(report["curve"]["diff_db"]) == len(report["curve"]["fit_db"]) == 20
    assert report["summary"]["distance_db"] > 0
    assert set(report["summary"]["band_thresholds_db"]) == set(report["diff"]["band_db"])
    assert "Middle" in to_markdown(result, {"mine": "mia.wav", "reference": ["ref.wav"]})
    import json

    json.dumps(report, allow_nan=False)  # strict JSON: the browser rejects Infinity/NaN
    assert report["eq_fit"]["stderr_points"]["bass"] is None  # unselected knob


def test_each_reference_uses_its_own_segment(tmp_path):
    mine, long_ref, short_ref = (tmp_path / n for n in ("mia.wav", "larga.wav", "corta.wav"))
    take = performance("riff", seed=1, seconds=12)
    for path in (mine, long_ref, short_ref):
        wavfile.write(path, SR, take)
    segments = [Segment(2.0, 11.0), Segment(None, 6.0)]
    result = run_comparison(mine, [long_ref, short_ref], reference_segments=segments)
    durations = [r.duration_s for r in result.references]
    assert durations == pytest.approx([9.0, 6.0], abs=0.01)
    # A shared range still applies to every reference.
    shared = run_comparison(mine, [long_ref, short_ref], reference_segment=Segment(1.0, 6.0))
    assert [r.duration_s for r in shared.references] == pytest.approx([5.0, 5.0], abs=0.01)
    with pytest.raises(ValueError, match="un tramo por referencia"):
        run_comparison(mine, [long_ref, short_ref], reference_segments=segments[:1])


def test_run_comparison_requires_reference(tmp_path):
    with pytest.raises(ValueError):
        run_comparison(tmp_path / "x.wav", [])


def test_learning_updates_calibration_only_for_eq_moves():
    cal = Calibration()
    ref = Amp(drive_db=6, treble_db=7.5)(performance("riff", seed=9, seconds=12))
    before = compare_arrays(
        Amp(drive_db=6)(performance("riff", seed=1, seconds=12)), [ref], SR, calibration=cal
    )
    # I raised Treble 30 points and on my gear that is 7.5 dB (2.5 dB per 10 points).
    after_audio = Amp(drive_db=6, treble_db=7.5)(performance("riff", seed=2, seconds=12))
    learn = LearnInput(before.mine.curve_db, {"treble": 30})
    after = compare_arrays(after_audio, [ref], SR, calibration=cal, learn=learn)
    assert after.learned["treble"] > 1.8
    assert cal.scales["treble"] > 1.5

    cal2 = Calibration()
    skip = compare_arrays(
        after_audio,
        [ref],
        SR,
        calibration=cal2,
        learn=LearnInput(before.mine.curve_db, {"treble": 30}, other_changes=True),
    )
    assert skip.learned == {} and cal2.scales["treble"] == 1.5


def test_identical_audio_gives_no_suggestions():
    y = Amp(drive_db=6)(performance("riff", seed=1, seconds=8))
    result = compare_arrays(y, [y.copy()], SR)
    assert result.suggestions == []
    assert np.allclose(result.diff.curve_db, 0)


def test_report_includes_device(tmp_path):
    mine, ref = tmp_path / "mia.wav", tmp_path / "ref.wav"
    wavfile.write(mine, SR, Amp(drive_db=6)(performance("riff", seed=1, seconds=12)))
    wavfile.write(ref, SR, Amp(drive_db=6, middle_db=6)(performance("riff", seed=2, seconds=12)))
    sources = {"mine": "mia.wav", "reference": ["ref.wav"]}
    result = run_comparison(mine, [ref], patch="MS 800: Middle=50 > ZNR")
    report = to_dict(result, sources)
    assert report["device"]["patch"][0] == {"block": "MS 800", "params": {"MID": 50}}
    first = report["suggestions"][0]
    change = first["device"]["changes"][0]
    assert first["device"]["block"] == "MS 800" and change["param"] == "MID"
    assert change["to"] == 50 + first["knob_delta"] == 50 + first["device"]["learn_points"]
    assert "En el pedal: MS 800 · Middle: 50 → " in to_markdown(result, sources)


@functools.cache
def _live_target():
    ref = analyze(performance("riff", seed=2, seconds=12), SR)
    return Target([ref], None, None)


def _hum(seconds, level=0.01, seed=0):
    t = np.arange(int(seconds * SR)) / SR
    hiss = np.random.default_rng(seed).normal(0, level / 5, len(t))
    return level * np.sin(2 * np.pi * 50 * t) + lfilter(*butter(2, [80, 3000], "band", fs=SR), hiss)


def _live(played, noise=0.0, rate=SR):
    quiet = resample(_hum(2, noise, seed=9), SR, rate)
    return compare_live(quiet[None], np.atleast_2d(played), rate, _live_target())


def _guitar(seconds, peak=0.5, pattern="riff", drive_db=0):
    y = performance(pattern, seed=1, seconds=seconds)
    y = Amp(drive_db=drive_db)(y) if drive_db else y
    return peak * y / np.abs(y).max()


@pytest.mark.parametrize("level", [1e-4, 0.005, 0.02])
def test_live_ignores_hum_without_guitar(level):
    hum = _hum(20, level)
    hum[10 * SR] += 0.3  # touching the strings does not turn the hum into guitar
    update = _live(hum, level)
    assert update.signal_s < 0.5
    assert update.comparison is None


@pytest.mark.parametrize("level", [0.0, 0.005, 0.02])
def test_live_pause_of_any_length_never_counts_as_guitar(level):
    guitar = _guitar(8.5)
    for pause_s in (1, 6, 11, 14, 18, 18.6, 19, 19.4):
        update = _live(np.concatenate([guitar, _hum(pause_s, level)]), level)
        assert update.signal_s < 10, pause_s
        # While there is enough guitar the result stays; later there is none.
        assert (update.comparison is not None) == (pause_s <= 11), pause_s


def test_live_hum_does_not_count_between_short_phrases():
    y = np.concatenate([np.concatenate([_guitar(0.5), _hum(1.2, 0.01)]) for _ in range(5)])
    assert _live(y, 0.01).signal_s < 6


@pytest.mark.parametrize(("pattern", "drive_db"), [("riff", 24), ("chords", 24), ("chords", 40)])
def test_live_hears_a_guitar_with_a_lot_of_gain(pattern, drive_db):
    update = _live(_guitar(10, 0.5, pattern, drive_db), 0.01)
    assert update.heard == "guitar"
    assert update.comparison is not None


@pytest.mark.parametrize("peak", [0.02, 0.5])
def test_live_asks_to_measure_the_noise_again_if_somebody_plays(peak):
    y = _guitar(12, peak)[None]
    quiet, played = y[:, : 2 * SR], y[:, 2 * SR :]
    update = compare_live(quiet, played, SR, _live_target())
    assert (update.heard, update.comparison) == ("noisy", None)
    # After some tries the measurement is accepted, because the room may always sound like that.
    assert compare_live(quiet, played, SR, _live_target(), any_noise=True).heard != "noisy"


def test_live_accepts_loud_hum():
    guitar = _guitar(10, 0.8)
    assert _live(guitar + _hum(20, 0.05)[: len(guitar)], 0.05).comparison is not None


@pytest.mark.parametrize("guitar_channel", [0, 2])
def test_live_finds_the_channel_with_the_guitar(guitar_channel):
    guitar = _guitar(10)
    n = len(guitar)
    guitar = guitar + _hum(20, 0.01)[:n]
    room = _hum(20, 0.001)  # a microphone that hears the amplifier from far away
    played = [0.1 * guitar + room[:n], np.zeros(n)]
    quiet = [room[-2 * SR :], np.zeros(2 * SR)]
    played.insert(guitar_channel, guitar)
    quiet.insert(guitar_channel, _hum(2, 0.01))
    update = compare_live(np.array(quiet), np.array(played), SR, _live_target())
    alone = compare_live(quiet[guitar_channel][None], guitar[None], SR, _live_target())
    assert update.comparison.diff.curve_db == alone.comparison.diff.curve_db


def test_live_without_sound():
    assert _live(np.zeros(5 * SR)).heard == "nothing"
    assert _live(np.zeros((1, 0))).heard == "nothing"
    y = np.zeros(20 * SR)
    y[-300:] = 0.5  # a note that has just started
    assert _live(y).comparison is None


def test_live_does_not_need_loud_guitar_but_says_it():
    update = _live(_guitar(10, 0.02))
    assert update.heard == "low"
    assert update.comparison is not None


def test_live_clipping_is_the_one_of_the_last_seconds():
    y = _guitar(10)
    y[SR] = 1.0
    assert _live(y).heard == "guitar"
    y[-SR] = 1.0
    assert _live(y).heard == "clipped"
    assert _live(np.clip(100 * y, -1, 1)).heard == "clipped"


def test_live_uses_only_the_last_window_at_the_rate_of_the_browser():
    update = _live(resample(_guitar(30), SR, 48_000), rate=48_000)
    assert update.comparison.mine.duration_s == pytest.approx(LIVE_WINDOW_S, abs=1)


def test_target_after_moving_a_knob_forgets_the_values():
    patch = [PatchBlock(load_catalog().find_effect("MS 800"), {"MID": 40})]
    song = SongStart("x.json", "X", "Y", "p", patch)
    moved = Target([], patch, song).after_a_change()
    assert [(b.effect.name, b.values) for b in moved.patch] == [("MS 800", {})]
    assert moved.song is None
    assert Target([], None, None).after_a_change().patch is None


@pytest.fixture
def fake_demucs(monkeypatch):
    """Replace the model: the "separated" guitar is a take with more Middle."""
    calls = []

    def separate(path):
        calls.append(path)
        guitar = Amp(drive_db=6, middle_db=6)(performance("riff", seed=2, seconds=12))
        return Stem(np.column_stack([guitar, guitar]).astype(np.float32), SR)

    monkeypatch.setattr(demucs, "separate_guitar", separate)
    return calls


@pytest.fixture
def mine(tmp_path):
    path = tmp_path / "mia.wav"
    wavfile.write(path, SR, Amp(drive_db=6)(performance("riff", seed=1, seconds=12)))
    return path


@pytest.fixture
def song(tmp_path):
    path = tmp_path / "tema.mp3"
    sf.write(path, performance("riff", seed=3, seconds=12), SR)
    return path


def test_song_gives_the_same_suggestions_as_its_guitar(tmp_path, fake_demucs, mine, song):
    from_song = run_comparison(mine, [], mix_paths=[song], cache_dir=tmp_path / "cache")
    export_guitar(song, tmp_path / "guitarra.wav", tmp_path / "cache")
    from_guitar = run_comparison(mine, [tmp_path / "guitarra.wav"])
    assert from_song.suggestions == from_guitar.suggestions
    assert from_song.suggestions[0].control_id == "middle"
    assert any("tema.mp3" in n and "separó" in n for n in from_song.recommendation.notes)
    assert not any("separó" in n for n in from_guitar.recommendation.notes)
    assert len(fake_demucs) == 1


@pytest.mark.parametrize(("bass_gain", "masked"), [(4, True), (0.05, False)])
def test_bass_lost_in_the_separation_is_not_suggested(tmp_path, monkeypatch, bass_gain, masked):
    """The guitar comes back without low end: only a loud bass can be the reason."""
    guitar = Amp(drive_db=6, bass_db=-6)(performance("riff", seed=10, seconds=24))
    bass = performance("riff", seed=20, seconds=24, transpose=-12, brightness=0.1)
    mine, song = tmp_path / "mia.wav", tmp_path / "tema.wav"
    sf.write(mine, Amp(drive_db=6)(performance("riff", seed=1, seconds=24)), SR)
    sf.write(song, (guitar + bass_gain * bass) / 5, SR)
    stem = Stem(np.column_stack([guitar, guitar]).astype(np.float32) / 5, SR)
    monkeypatch.setattr(demucs, "separate_guitar", lambda path: stem)
    result = run_comparison(mine, [], mix_paths=[song], cache_dir=tmp_path / "cache")
    notes = [n for n in result.recommendation.notes if "No se puede saber" in n]
    assert any(s.control_id == "bass" for s in result.suggestions) is not masked
    assert len(notes) == masked


def test_advice_never_carries_a_file_name(tmp_path, fake_demucs, mine, song):
    """On a real report, so a new field or note that names a file fails here (B0005)."""
    own, isolated, mix = (tmp_path / f"{n}.wav" for n in ("ana-toma", "ana-cover", "ana-demo"))
    own.write_bytes(mine.read_bytes())
    isolated.write_bytes(mine.read_bytes())
    mix.write_bytes(song.read_bytes())
    # Two songs: with the median, the change that they share is still suggested.
    songs = [mix, song]
    result = run_comparison(
        own, [isolated], mix_paths=songs, patch="NYC Muff", cache_dir=tmp_path / "cache"
    )
    sources = {"mine": str(own), "reference": [str(p) for p in (isolated, *songs)]}
    report = tmp_path / "informe.json"
    report.write_text(to_json(result, sources), encoding="utf-8")
    assert "La guitarra de ana-demo.wav" in report.read_text(encoding="utf-8")
    request = prepare_advice(report)
    for name in ("ana-", "tema.mp3", str(tmp_path)):
        assert name not in request.system + request.data


def test_song_and_reference_are_combined(tmp_path, fake_demucs, mine, song):
    result = run_comparison(mine, [mine], mix_paths=[song], cache_dir=tmp_path / "cache")
    assert len(result.references) == 2


def test_another_range_does_not_run_the_model_again(tmp_path, fake_demucs, mine, song):
    for segment in (Segment(0, 8), Segment(2, 10)):
        run_comparison(
            mine, [], mix_paths=[song], mix_segment=segment, cache_dir=tmp_path / "cache"
        )
    assert len(fake_demucs) == 1


def test_errors_name_the_song_and_come_before_separating(tmp_path, fake_demucs, mine, song):
    cache_dir = tmp_path / "cache"
    with pytest.raises(AudioLoadError):
        run_comparison(tmp_path / "nada.wav", [], mix_paths=[song], cache_dir=cache_dir)
    with pytest.raises(AudioLoadError, match="No existe el archivo: .*otra.mp3"):
        run_comparison(mine, [], mix_paths=[song, tmp_path / "otra.mp3"], cache_dir=cache_dir)
    assert fake_demucs == []
    with pytest.raises(AudioLoadError, match=r"^tema\.mp3: "):
        run_comparison(mine, [], mix_paths=[song], mix_segment=Segment(60, 90), cache_dir=cache_dir)
    assert fake_demucs == []


def test_each_range_applies_to_its_own_kind_of_reference(tmp_path, fake_demucs, mine, song):
    result = run_comparison(
        mine,
        [mine],
        mix_paths=[song],
        reference_segment=Segment(0, 5),
        mix_segment=Segment(2, 10),
        cache_dir=tmp_path / "cache",
    )
    assert [round(r.duration_s) for r in result.references] == [5, 8]


@pytest.mark.parametrize("song_gain", [1.0, 0.05])
def test_range_without_guitar_is_an_error(tmp_path, monkeypatch, mine, song, song_gain):
    """The limit follows the level of the song: a quiet master is not a song without guitar."""
    mix = performance("riff", seed=3, seconds=12) * song_gain
    sf.write(song, mix, SR)

    def stem(gain_db):
        guitar = (mix * 10 ** (gain_db / 20)).astype(np.float32)
        return lambda path: Stem(np.column_stack([guitar, guitar]), SR)

    monkeypatch.setattr(demucs, "separate_guitar", stem(-14))
    run_comparison(mine, [], mix_paths=[song], cache_dir=tmp_path / "with guitar")
    monkeypatch.setattr(demucs, "separate_guitar", stem(-38))
    with pytest.raises(SeparationError, match="tema.mp3: Demucs casi no encontró guitarra"):
        run_comparison(mine, [], mix_paths=[song], cache_dir=tmp_path / "cache")


def test_silent_range_is_an_error_before_separating(tmp_path, fake_demucs, mine):
    path = tmp_path / "tema.wav"
    audio = np.concatenate([np.zeros(SR * 4), performance("riff", seed=3, seconds=8)])
    sf.write(path, audio, SR)
    with pytest.raises(SeparationError, match="tema.wav: ese tramo está en silencio"):
        run_comparison(mine, [], mix_paths=[path], mix_segment=Segment(0, 3.5))
    assert fake_demucs == []


def test_constant_offset_is_not_guitar(tmp_path, monkeypatch, mine, song):
    leftovers = performance("riff", seed=3, seconds=12) * 10 ** (-45 / 20) + 0.05
    stem = Stem(np.column_stack([leftovers, leftovers]).astype(np.float32), SR)
    monkeypatch.setattr(demucs, "separate_guitar", lambda path: stem)
    with pytest.raises(SeparationError, match="casi no encontró guitarra"):
        run_comparison(mine, [], mix_paths=[song], cache_dir=tmp_path / "cache")


def test_export_guitar_rejects_bad_outputs_before_separating(tmp_path, fake_demucs, mine):
    with pytest.raises(ValueError, match="WAV o FLAC"):
        export_guitar(mine, tmp_path / "guitarra.mp3")
    before = mine.read_bytes()
    with pytest.raises(ValueError, match="propia canción"):
        export_guitar(mine, tmp_path / "." / "mia.wav")
    assert mine.read_bytes() == before and fake_demucs == []
