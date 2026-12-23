""" "Compare" use case: shared by the CLI, the web interface and the evaluation."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from tonematch.analysis.compare import ToneDiff, compare
from tonematch.analysis.features import AnalysisError, ToneProfile, analyze
from tonematch.audio.io import AudioLoadError, load_audio
from tonematch.catalog.loader import Catalog, load_catalog
from tonematch.catalog.patch import PatchBlock, parse_patch
from tonematch.recommend.calibration import Calibration
from tonematch.recommend.device import DeviceTarget, map_to_device
from tonematch.recommend.engine import Recommendation, Suggestion, recommend
from tonematch.separation import cache, demucs
from tonematch.separation.stem import SeparationError


@dataclass(frozen=True)
class Segment:
    start_s: float | None = None
    end_s: float | None = None


# Below this level, the separated guitar of a range is only what the model left behind.
MIN_GUITAR_DBFS = -60.0
EXPORT_SUFFIXES = {".wav", ".flac"}
FULL_SEGMENT = Segment()  # no trimming: the whole file


@dataclass(frozen=True)
class LearnInput:
    """Previous take with the same references, and the EQ knobs moved since then."""

    previous_mine_curve: list[float]
    applied_points: dict[str, float]  # signed, e.g. {"middle": 30, "bass": -20}
    other_changes: bool = False  # Gain/compressor/graphic EQ moved: nothing is learned


@dataclass
class ComparisonResult:
    mine: ToneProfile
    references: list[ToneProfile]
    diff: ToneDiff
    recommendation: Recommendation
    calibration: Calibration
    catalog: Catalog
    patch: list[PatchBlock] | None  # None: not given
    targets: list[DeviceTarget]  # one per suggestion, in the same order
    learned: dict[str, float] = field(default_factory=dict)

    @property
    def suggestions(self) -> list[Suggestion]:
        return self.recommendation.suggestions

    @property
    def reference(self) -> ToneProfile:
        return self.references[0]


def profile_file(path: str | Path, segment: Segment = FULL_SEGMENT) -> ToneProfile:
    audio = load_audio(path, start_s=segment.start_s, end_s=segment.end_s)
    try:
        return analyze(audio.samples, audio.sample_rate)
    except AnalysisError as exc:  # say which file failed
        raise AnalysisError(f"{Path(path).name}: {exc}") from exc


def separate_song(path: str | Path, cache_dir: Path | None = None) -> Path:
    """Return the path of the guitar of a full song, separating it only the first time.

    `cache_dir` is `~/.tonematch/separated` by default. Raises `SeparationError`.
    """
    return cache.get_or_separate(Path(path), demucs.MODEL, demucs.separate_guitar, cache_dir)


def export_guitar(song: str | Path, out: str | Path, cache_dir: Path | None = None) -> None:
    """Write the guitar of `song` to `out`, a WAV or FLAC file.

    Raises `ValueError` if `out` has another format or is the song itself, before separating.
    """
    song, out = Path(song), Path(out)
    if out.suffix.lower() not in EXPORT_SUFFIXES:
        raise ValueError(f"{out.name}: la salida debe ser WAV o FLAC.")
    if out.resolve() == song.resolve() or (out.exists() and song.exists() and out.samefile(song)):
        raise ValueError("La salida es la propia canción. Elige otro nombre con --out.")
    cache.export(separate_song(song, cache_dir), out)


def _profile_song(path: str | Path, segment: Segment, cache_dir: Path | None) -> ToneProfile:
    guitar, name = separate_song(path, cache_dir), Path(path).name
    try:
        audio = load_audio(guitar, start_s=segment.start_s, end_s=segment.end_s)
    except AudioLoadError as exc:  # name the song, not the cached file
        raise AudioLoadError(str(exc).replace(guitar.name, name, 1)) from exc
    rms = float(np.sqrt(np.mean(np.square(audio.samples, dtype=np.float64))))
    if rms < 10 ** (MIN_GUITAR_DBFS / 20):
        raise SeparationError(f"{name}: casi no hay guitarra en ese tramo. Elige otro.")
    try:
        return analyze(audio.samples, audio.sample_rate)
    except AnalysisError as exc:
        raise AnalysisError(f"{name}: {exc}") from exc


def _separation_note(song_paths: Sequence[str | Path]) -> str:
    names = ", ".join(Path(p).name for p in song_paths)
    return (
        f"La guitarra de {names} se separó de la mezcla con {demucs.MODEL}. Puede conservar "
        "restos de otros instrumentos: confirma de oído los cambios de EQ."
    )


def read_patch(text: str | None) -> list[PatchBlock] | None:
    """Patch written by the user; empty means that none was given."""
    return parse_patch(text, load_catalog()) if text and text.strip() else None


def _finish(
    mine: ToneProfile,
    refs: list[ToneProfile],
    calibration: Calibration | None,
    learn: LearnInput | None,
    patch: list[PatchBlock] | None = None,
) -> ComparisonResult:
    cal = calibration or Calibration()
    learned: dict[str, float] = {}
    if learn and not learn.other_changes and len(learn.previous_mine_curve) == len(mine.curve_db):
        learned = cal.learn_from_takes(
            learn.previous_mine_curve, mine.curve_db, learn.applied_points
        )
    diff = compare(mine, refs)
    rec = recommend(diff, cal)
    catalog = load_catalog()
    targets = map_to_device(rec.suggestions, catalog, patch, cal.scales)
    return ComparisonResult(mine, refs, diff, rec, cal, catalog, patch, targets, learned)


def compare_arrays(
    mine: np.ndarray,
    refs: list[np.ndarray],
    sample_rate: int,
    *,
    calibration: Calibration | None = None,
    learn: LearnInput | None = None,
) -> ComparisonResult:
    if not refs:
        raise ValueError("Se necesita al menos una referencia.")
    return _finish(
        analyze(mine, sample_rate), [analyze(r, sample_rate) for r in refs], calibration, learn
    )


def run_comparison(
    mine_path: str | Path,
    reference_paths: list[str | Path],
    *,
    mine_segment: Segment = FULL_SEGMENT,
    reference_segment: Segment = FULL_SEGMENT,
    calibration: Calibration | None = None,
    learn: LearnInput | None = None,
    patch: str | None = None,
    song_paths: Sequence[str | Path] = (),
    song_segment: Segment = FULL_SEGMENT,
    cache_dir: Path | None = None,
) -> ComparisonResult:
    """Analyze your recording and the references, compare them and generate suggestions.

    `song_paths` are full songs: their guitar is separated and used as one more reference,
    after `reference_paths`. `song_segment` applies only to them, because a song and a cover
    do not share a timeline. They can raise `SeparationError`.

    `patch` is the patch text (see `catalog/patch.py`). Raises `PatchError` if it cannot be
    understood, and `AudioLoadError` or `AnalysisError` if a file is not usable.
    """
    if not reference_paths and not song_paths:
        raise ValueError("Se necesita al menos una referencia o una canción.")
    blocks = read_patch(patch)  # before the analysis: a typo fails right away
    for path in song_paths:
        cache.check_song(Path(path))
    mine = profile_file(mine_path, mine_segment)
    refs = [profile_file(p, reference_segment) for p in reference_paths]
    # Separating takes minutes, so it goes after everything that can fail quickly.
    refs += [_profile_song(p, song_segment, cache_dir) for p in song_paths]
    result = _finish(mine, refs, calibration, learn, blocks)
    if song_paths:
        result.recommendation.notes.append(_separation_note(song_paths))
    return result
