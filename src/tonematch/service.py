"""Use cases shared by the CLI, the web interface and the evaluation: compare, song sheets and advice."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from tonematch.advise.check import Advice, check_reply
from tonematch.advise.client import Reply, send
from tonematch.advise.request import AdviceError, AdviceRequest, build_request
from tonematch.analysis.compare import ToneDiff, compare
from tonematch.analysis.features import AnalysisError, ToneProfile, analyze
from tonematch.audio.io import load_audio
from tonematch.catalog.loader import Catalog, load_catalog
from tonematch.catalog.patch import PatchBlock, parse_patch
from tonematch.recommend.calibration import Calibration
from tonematch.recommend.device import DeviceTarget, map_to_device
from tonematch.recommend.engine import Recommendation, Suggestion, recommend
from tonematch.songs.io import SongFileError, create_sheet, read_sheet, sheet_files, sheet_path
from tonematch.songs.lint import lint_song
from tonematch.songs.model import Issue, Song, read_song


@dataclass(frozen=True)
class Segment:
    start_s: float | None = None
    end_s: float | None = None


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
    reference_segments: list[Segment] | None = None,
    calibration: Calibration | None = None,
    learn: LearnInput | None = None,
    patch: str | None = None,
) -> ComparisonResult:
    """Analyze your recording and the references, compare them and generate suggestions.

    `reference_segment` applies to every reference. `reference_segments` gives one range per
    reference, in the same order, and takes priority; it raises `ValueError` if the counts differ.

    `patch` is the patch text (see `catalog/patch.py`). Raises `PatchError` if it cannot be
    understood, and `AudioLoadError` or `AnalysisError` if a file is not usable.
    """
    if not reference_paths:
        raise ValueError("Se necesita al menos una referencia.")
    segments = (
        [reference_segment] * len(reference_paths)
        if reference_segments is None
        else reference_segments
    )
    if len(segments) != len(reference_paths):
        raise ValueError("Se necesita un tramo por referencia.")
    blocks = read_patch(patch)  # before the analysis: a typo fails right away
    mine = profile_file(mine_path, mine_segment)
    refs = [profile_file(p, s) for p, s in zip(reference_paths, segments, strict=True)]
    return _finish(mine, refs, calibration, learn, blocks)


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


def prepare_advice(
    report_path: str | Path, song: Song | None = None, patch_id: str | None = None
) -> AdviceRequest:
    """Read a JSON report and build what would be sent to the LLM, without sending it.

    `patch_id` chooses the patch of a sheet that has several. Raises `AdviceError`.
    """
    path = Path(report_path)
    try:
        report = json.loads(path.read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise AdviceError(f"No se pudo leer {path}: {exc.strerror}") from exc
    except ValueError as exc:  # invalid JSON or not UTF-8
        raise AdviceError(f"{path.name} no es un JSON válido.") from exc
    return build_request(report, load_catalog(), song, patch_id)


def request_advice(request: AdviceRequest) -> tuple[Advice, Reply]:
    """Send the request to the LLM and check its plan. Uses the network and costs money."""
    reply = send(request)
    return check_reply(reply.data, request, load_catalog()), reply
