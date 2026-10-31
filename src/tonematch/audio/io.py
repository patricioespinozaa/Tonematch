"""Carga de audio: lee un archivo, lo pasa a mono y lo remuestrea a una frecuencia común."""

from __future__ import annotations

from dataclasses import dataclass
from math import gcd
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

DEFAULT_SAMPLE_RATE = 44_100


class AudioLoadError(Exception):
    """El archivo no se pudo leer o no contiene audio utilizable."""


@dataclass(frozen=True)
class Audio:
    samples: np.ndarray  # mono, float32 en [-1, 1]
    sample_rate: int
    source: str

    @property
    def duration_s(self) -> float:
        return len(self.samples) / self.sample_rate


def _read(path: Path) -> tuple[np.ndarray, int]:
    """Lee con soundfile (WAV, FLAC, OGG, MP3 con libsndfile >= 1.1).

    Si soundfile no está instalado, cae a scipy, que solo lee WAV.
    """
    try:
        import soundfile as sf
    except ImportError:  # pragma: no cover - depende del entorno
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
    except Exception as exc:  # soundfile lanza distintos tipos según el formato
        raise AudioLoadError(f"{path.name}: no se pudo leer ({exc}).") from exc
    return data, int(sr)


def load_audio(
    path: str | Path,
    *,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    start_s: float | None = None,
    end_s: float | None = None,
) -> Audio:
    """Carga `path` como mono a `sample_rate`, recortando opcionalmente [start_s, end_s)."""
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

    if sr != sample_rate and len(data):
        g = gcd(sr, sample_rate)
        data = resample_poly(data, sample_rate // g, sr // g).astype(np.float32)

    if len(data) < sample_rate // 2:
        raise AudioLoadError(f"{path.name}: el fragmento dura menos de 0,5 s.")

    return Audio(samples=data.astype(np.float32), sample_rate=sample_rate, source=str(path))
