"""Use cases shared by the CLI, the web interface and the evaluation: compare and song sheets."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from tonematch.analysis.compare import ToneDiff, compare
from tonematch.analysis.features import (
    PLAYED_MIN_DB,
    PLAYED_OVER_NOISE_DB,
    AnalysisError,
    ToneProfile,
    analyze,
    frame_level_db,
    played_part,
)
from tonematch.audio.io import DEFAULT_SAMPLE_RATE, load_audio, resample
from tonematch.catalog.loader import Catalog, load_catalog
from tonematch.catalog.patch import PatchBlock, parse_patch
from tonematch.recommend.calibration import Calibration
from tonematch.recommend.device import DeviceTarget, map_to_device
from tonematch.recommend.engine import Recommendation, Suggestion, recommend
from tonematch.songs.apply import Applied, ApplyError, apply_changes, pick_patch, set_amp, to_patch
from tonematch.songs.io import (
    SongFileError,
    create_sheet,
    read_sheet,
    save_sheet,
    sheet_files,
    sheet_path,
)
from tonematch.songs.lint import lint_song
from tonematch.songs.model import Issue, Song, read_song


@dataclass(frozen=True)
class Segment:
    start_s: float | None = None
    end_s: float | None = None


# Live mode (F0006). Values measured in the F0006 record.
LIVE_WINDOW_S = 20.0  # the comparison uses what was played in the last seconds
LIVE_NEEDED_S = 8.0  # enough to find a 6 dB change without false suggestions
LIVE_QUIET_S = 2.0  # without playing, to measure the noise of the pedal before comparing
LIVE_NOISE_RANGE_DB = 3.0  # noise varies less than this in that time, and strings more
LIVE_LOW_PEAK_DB = -30.0  # it can be compared, but more gain gives a better measurement
LIVE_RECENT_S = 4.0  # clipping is looked for since the previous update, so it follows the gain
CLIP_LEVEL = 0.995  # an input this close to full scale is distorted by the interface

FULL_SEGMENT = Segment()  # no trimming: the whole file


@dataclass(frozen=True)
class LearnInput:
    """Previous take with the same references, and the EQ knobs moved since then."""

    previous_mine_curve: list[float]
    applied_points: dict[str, float]  # signed, e.g. {"middle": 30, "bass": -20}
    other_changes: bool = False  # Gain/compressor/graphic EQ moved: nothing is learned


@dataclass(frozen=True)
class SongStart:
    """Patch of a song sheet used as the starting point of a comparison."""

    file: str
    title: str
    artist: str
    patch: str  # id inside the sheet
    blocks: list[PatchBlock]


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
    song: SongStart | None = None  # None: the patch was not taken from a sheet

    @property
    def suggestions(self) -> list[Suggestion]:
        return self.recommendation.suggestions

    @property
    def reference(self) -> ToneProfile:
        return self.references[0]


@dataclass(frozen=True)
class Target:
    """What to get close to, already analyzed: the references and the pedal patch."""

    references: list[ToneProfile]
    patch: list[PatchBlock] | None
    song: SongStart | None

    def after_a_change(self) -> Target:
        """Return the target once a knob was moved: the patch has unknown values from then on."""
        blocks = self.patch and [PatchBlock(b.effect) for b in self.patch]
        return Target(self.references, blocks, None)


@dataclass(frozen=True)
class LiveUpdate:
    """What is heard now. `comparison` is None until there is enough guitar.

    `heard` is "guitar", "nothing", "low", "clipped" or "noisy" (something
    was sounding while the noise was measured).
    """

    signal_s: float
    heard: str
    comparison: ComparisonResult | None


def profile_file(path: str | Path, segment: Segment = FULL_SEGMENT) -> ToneProfile:
    audio = load_audio(path, start_s=segment.start_s, end_s=segment.end_s)
    try:
        return analyze(audio.samples, audio.sample_rate)
    except AnalysisError as exc:  # say which file failed
        raise AnalysisError(f"{Path(path).name}: {exc}") from exc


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


def load_target(
    reference_paths: list[str | Path],
    *,
    segments: list[Segment],
    patch: str | None = None,
    song: SongStart | None = None,
) -> Target:
    """Analyze the references and read the patch, to compare with them once or many times.

    `segments` has one range per reference. `patch` is the patch text (see `catalog/patch.py`)
    and `song` the patch of a sheet (see `song_start`); only one of them can be given.
    """
    if not reference_paths:
        raise ValueError("Se necesita al menos una referencia.")
    if len(segments) != len(reference_paths):
        raise ValueError("Se necesita un tramo por referencia.")
    # Before the analysis: a typo fails right away.
    blocks = read_patch(patch)
    if song:
        if blocks:
            raise ValueError("Indica tu patch o una ficha, no las dos cosas.")
        blocks = song.blocks
    refs = [profile_file(p, s) for p, s in zip(reference_paths, segments, strict=True)]
    return Target(refs, blocks, song)


def compare_live(
    quiet: np.ndarray,
    played: np.ndarray,
    sample_rate: int,
    target: Target,
    calibration: Calibration | None = None,
    *,
    any_noise: bool = False,
) -> LiveUpdate:
    """Compare the last seconds played with the target.

    `quiet` was recorded without playing, with the pedal as it is now, and `played` afterwards.
    Both have one row per channel, in [-1, 1]. `any_noise` accepts a noise that varies like
    strings, for rooms and pedals that always sound like that.
    """
    noise = np.array([np.percentile(frame_level_db(c), [5, 95]) for c in quiet])
    noise_db = np.maximum(noise[:, 1], PLAYED_MIN_DB)
    varies = (noise[:, 1] > PLAYED_MIN_DB) & (np.ptp(noise, axis=1) > LIVE_NOISE_RANGE_DB)
    if varies.any() and not any_noise:
        return LiveUpdate(0.0, "noisy", None)
    if not played.shape[1]:
        return LiveUpdate(0.0, "nothing", None)
    # The guitar is in the loudest channel among those that rise above their noise.
    level = np.array([np.percentile(frame_level_db(c), 95) for c in played])
    rises = level > noise_db + PLAYED_OVER_NOISE_DB
    best = int(np.argmax(np.where(rises, level, level - 1000)))
    samples = played[best]
    clipped = np.abs(samples[-int(LIVE_RECENT_S * sample_rate) :]).max() >= CLIP_LEVEL
    y = resample(samples, sample_rate)[-int(LIVE_WINDOW_S * DEFAULT_SAMPLE_RATE) :]
    part, signal_s = played_part(y, DEFAULT_SAMPLE_RATE, noise_db[best])
    if clipped:
        heard = "clipped"
    elif not signal_s:
        heard = "nothing"
    elif np.abs(part).max() < _amplitude(LIVE_LOW_PEAK_DB):
        heard = "low"
    else:
        heard = "guitar"
    if signal_s < LIVE_NEEDED_S:
        return LiveUpdate(signal_s, heard, None)
    result = _finish(
        analyze(part, DEFAULT_SAMPLE_RATE), target.references, calibration, None, target.patch
    )
    result.song = target.song
    return LiveUpdate(signal_s, heard, result)


def _amplitude(db: float) -> float:
    return 10 ** (db / 20)


def run_comparison(
    mine_path: str | Path,
    reference_paths: list[str | Path],
    *,
    mine_segment: Segment = FULL_SEGMENT,
    reference_segment: Segment = FULL_SEGMENT,
    reference_segments: list[Segment] | None = None,
    calibration: Calibration | None = None,
    learn: LearnInput | None = None,
    patch: str | None = None,
    song: SongStart | None = None,
) -> ComparisonResult:
    """Analyze your recording and the references, compare them and generate suggestions.

    `reference_segment` applies to every reference. `reference_segments` gives one range per
    reference, in the same order, and takes priority; it raises `ValueError` if the counts differ.

    `patch` and `song` are the ones of `load_target`. Raises `PatchError` if the patch cannot
    be understood, and `AudioLoadError` or `AnalysisError` if a file is not usable.
    """
    if reference_segments is None:
        reference_segments = [reference_segment] * len(reference_paths)
    target = load_target(reference_paths, segments=reference_segments, patch=patch, song=song)
    mine = profile_file(mine_path, mine_segment)
    result = _finish(mine, target.references, calibration, learn, target.patch)
    result.song = song
    return result


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of validating a sheet. `song` is None if there are errors."""

    song: Song | None
    issues: list[Issue]

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.level == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.level == "warning"]


def validate_song(data: Any) -> ValidationResult:
    """Check the shape of a sheet and, if it is right, how its patches are built."""
    song, errors = read_song(data)
    return ValidationResult(song, errors if song is None else lint_song(song, load_catalog()))


def load_song(target: str | Path, folder: str | Path | None = None) -> ValidationResult:
    """Read and validate a sheet given by slug or path. A file problem is an error of the sheet."""
    try:
        data = read_sheet(sheet_path(target, folder))
    except SongFileError as exc:
        return ValidationResult(None, [Issue("error", "(archivo)", str(exc))])
    return validate_song(data)


def create_song(slug: str, folder: str | Path | None = None) -> Path:
    """Create a sheet from the template. Raises `SongFileError` if it exists or cannot be made."""
    return create_sheet(slug, folder)


def list_songs(folder: str | Path | None = None) -> list[tuple[str, ValidationResult]]:
    """Return every sheet in the folder with its validation, by name."""
    return [(path.stem, load_song(path)) for path in sheet_files(folder)]


def _valid_song(target: str | Path, folder: str | Path | None) -> tuple[Path, Any, Song]:
    """Read a sheet that must be right. Raises `SongFileError` with its first error."""
    path = sheet_path(target, folder)
    data = read_sheet(path)
    song, errors = read_song(data)
    if song is None:
        first = errors[0]
        raise SongFileError(f"La ficha {path.name} no es válida. {first.path}: {first.message}")
    return path, data, song


def song_start(
    target: str | Path, patch_id: str | None = None, folder: str | Path | None = None
) -> SongStart:
    """Return the patch of a sheet, ready to compare. Raises `ValueError` if it cannot be used."""
    path, _, song = _valid_song(target, folder)
    patch = pick_patch(song, patch_id)
    return SongStart(path.name, song.title, song.artist, patch.id, to_patch(patch, load_catalog()))


def apply_to_song(
    target: str | Path,
    *,
    report: dict | None = None,
    numbers: list[int] | None = None,
    amp: dict[str, float] | None = None,
    patch_id: str | None = None,
    folder: str | Path | None = None,
) -> Applied:
    """Save in a sheet the suggestions of its report that were applied, and new amp positions.

    `numbers` counts the suggestions from 1. The previous sheet stays in a `.bak` file. The
    file is not written if nothing changes. Raises `ValueError` if the report is not usable.
    """
    path, data, song = _valid_song(target, folder)
    result = Applied(data)
    if report is not None:
        try:
            result = apply_changes(data, song, report, numbers or [], load_catalog())
            patch_id = patch_id or report["song"]["patch"]
        except (KeyError, TypeError, AttributeError) as exc:
            raise ApplyError("El informe no tiene el formato esperado. Compara otra vez.") from exc
    if amp:
        knobs = set_amp(result.data, song, patch_id, amp)
        result = Applied(knobs.data, result.saved + knobs.saved, result.skipped + knobs.skipped)
    if result.saved:
        # A report is a file anyone can edit: never leave a sheet that is not valid.
        _, errors = read_song(result.data)
        if errors:
            raise ApplyError(f"No guardo la ficha: {errors[0].path}: {errors[0].message}")
        save_sheet(path, result.data)
    return result
