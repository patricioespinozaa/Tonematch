"""Caso de uso "comparar": lo comparten la CLI, la interfaz web y la evaluación."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from tonematch.analysis.compare import ToneDiff, compare
from tonematch.analysis.features import AnalysisError, ToneProfile, analyze
from tonematch.audio.io import load_audio
from tonematch.catalog.loader import Catalog, load_catalog
from tonematch.catalog.patch import PatchBlock, parse_patch
from tonematch.recommend.calibration import Calibration
from tonematch.recommend.device import DeviceTarget, map_to_device
from tonematch.recommend.engine import Recommendation, Suggestion, recommend


@dataclass(frozen=True)
class Segment:
    start_s: float | None = None
    end_s: float | None = None


FULL_SEGMENT = Segment()  # sin recorte: el archivo completo


@dataclass(frozen=True)
class LearnInput:
    """Toma anterior con las mismas referencias y las perillas EQ que se movieron desde entonces."""

    previous_mine_curve: list[float]
    applied_points: dict[str, float]  # con signo, p. ej. {"middle": 30, "bass": -20}
    other_changes: bool = False  # se movió Gain/compresor/EQ gráfico: no se aprende


@dataclass
class ComparisonResult:
    mine: ToneProfile
    references: list[ToneProfile]
    diff: ToneDiff
    recommendation: Recommendation
    calibration: Calibration
    catalog: Catalog
    patch: list[PatchBlock] | None  # None: no se indicó
    targets: list[DeviceTarget]  # uno por sugerencia, en el mismo orden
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
    except AnalysisError as exc:  # indicar qué archivo falló
        raise AnalysisError(f"{Path(path).name}: {exc}") from exc


def read_patch(text: str | None) -> list[PatchBlock] | None:
    """Patch escrito por el usuario; vacío significa que no se indicó."""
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
) -> ComparisonResult:
    """Analiza tu grabación y las referencias, las compara y genera sugerencias.

    `patch` es el texto del patch (ver `catalog/patch.py`). Lanza `PatchError` si no se
    entiende, y `AudioLoadError` o `AnalysisError` si algún archivo no sirve.
    """
    if not reference_paths:
        raise ValueError("Se necesita al menos una referencia.")
    blocks = read_patch(patch)  # antes del análisis: un error de tipeo falla al instante
    mine = profile_file(mine_path, mine_segment)
    refs = [profile_file(p, reference_segment) for p in reference_paths]
    return _finish(mine, refs, calibration, learn, blocks)
