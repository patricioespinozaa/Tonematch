"""Audio loading: reads a file, converts it to mono and resamples it to a common rate."""

from __future__ import annotations

from dataclasses import dataclass
from math import gcd
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

DEFAULT_SAMPLE_RATE = 44_100


class AudioLoadError(Exception):
    """The file could not be read or does not contain usable audio."""


@dataclass(frozen=True)
class Audio:
    samples: np.ndarray  # mono, float32 in [-1, 1]
    sample_rate: int
    source: str

    @property
    def duration_s(self) -> float:
        return len(self.samples) / self.sample_rate


def _read(path: Path) -> tuple[np.ndarray, int]:
    """Read with soundfile (WAV, FLAC, OGG, MP3 with libsndfile >= 1.1).

    If soundfile is not installed, fall back to scipy, which only reads WAV.
    """
    try:
        import soundfile as sf
    except ImportError:  # pragma: no cover - depends on the environment
        if path.suffix.lower() != ".wav":
            raise AudioLoadError(
                f"{path.name}: sin 'soundfile' instalado solo se admite WAV."
            ) from None
        from scipy.io import wavfile

        sr, raw = wavfile.read(path)
        data = raw.astype(np.float32)
        if np.issubdtype(raw.dtype, np.integer):
            data /= float(np.iinfo(raw.dtype).max)
        return data, int(sr)

    try:
        data, sr = sf.read(path, dtype="float32", always_2d=False)
    except Exception as exc:  # soundfile raises different types depending on the format
        raise AudioLoadError(f"{path.name}: no se pudo leer ({exc}).") from exc
    return data, int(sr)


def resample(data: np.ndarray, sr: int, sample_rate: int = DEFAULT_SAMPLE_RATE) -> np.ndarray:
    """Return mono samples at `sample_rate`."""
    if sr == sample_rate or not len(data):
        return data
    g = gcd(sr, sample_rate)
    return resample_poly(data, sample_rate // g, sr // g).astype(np.float32)


def load_audio(
    path: str | Path,
    *,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    start_s: float | None = None,
    end_s: float | None = None,
) -> Audio:
    """Load `path` as mono at `sample_rate`, optionally trimming to [start_s, end_s)."""
    path = Path(path)
    if not path.is_file():
        raise AudioLoadError(f"No existe el archivo: {path}")

    data, sr = _read(path)
    if data.ndim == 2:
        data = data.mean(axis=1)

    if start_s is not None or end_s is not None:
        start = int((start_s or 0.0) * sr)
        end = int(end_s * sr) if end_s is not None else len(data)
        data = data[start:end]

    data = resample(data, sr, sample_rate)
    if len(data) < sample_rate // 2:
        raise AudioLoadError(f"{path.name}: el fragmento dura menos de 0,5 s.")

    return Audio(samples=data.astype(np.float32), sample_rate=sample_rate, source=str(path))
