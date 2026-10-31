"""Caso de uso "comparar": lo comparten la CLI y la interfaz web."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from tonematch.analysis.compare import ToneDiff, average_profiles, compare
from tonematch.analysis.features import AnalysisError, ToneProfile, analyze
from tonematch.audio.io import load_audio
from tonematch.recommend.rules import Suggestion, suggest


@dataclass(frozen=True)
class Segment:
    start_s: float | None = None
    end_s: float | None = None


WHOLE_FILE = Segment()  # sin recorte; Segment es inmutable, se puede compartir


@dataclass(frozen=True)
class ComparisonResult:
    mine: ToneProfile
    reference: ToneProfile
    diff: ToneDiff
    suggestions: list[Suggestion]


def profile_file(path: str | Path, segment: Segment = WHOLE_FILE) -> ToneProfile:
    audio = load_audio(path, start_s=segment.start_s, end_s=segment.end_s)
    try:
        return analyze(audio.samples, audio.sample_rate)
    except AnalysisError as exc:  # indicar qué archivo falló
        raise AnalysisError(f"{Path(path).name}: {exc}") from exc


def run_comparison(
    mine_path: str | Path,
    reference_paths: list[str | Path],
    *,
    mine_segment: Segment = WHOLE_FILE,
    reference_segment: Segment = WHOLE_FILE,
) -> ComparisonResult:
    """Analiza tu grabación y las referencias, las compara y genera sugerencias.

    Lanza `AudioLoadError` o `AnalysisError` si algún archivo no sirve.
    """
    if not reference_paths:
        raise ValueError("Se necesita al menos una referencia.")
    mine = profile_file(mine_path, mine_segment)
    reference = average_profiles([profile_file(p, reference_segment) for p in reference_paths])
    diff = compare(mine, reference)
    return ComparisonResult(mine, reference, diff, suggest(diff))
