"""Diferencia entre el perfil tonal propio y el de referencia (canción original o cover)."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from tonematch.analysis.features import ToneProfile


@dataclass(frozen=True)
class ToneDiff:
    """Todas las diferencias son `referencia - mía`: positivo = a mí me falta."""

    band_db: dict[str, float]
    centroid_ratio: float  # >1: la referencia es más brillante
    flatness_ratio: float  # >1: la referencia suena más saturada
    crest_db: float  # <0: la referencia está más comprimida

    def to_dict(self) -> dict:
        return asdict(self)


def compare(mine: ToneProfile, reference: ToneProfile) -> ToneDiff:
    band = {
        name: round(reference.band_levels_db[name] - mine.band_levels_db[name], 2)
        for name in mine.band_levels_db
    }
    return ToneDiff(
        band_db=band,
        centroid_ratio=round(reference.spectral_centroid_hz / mine.spectral_centroid_hz, 3),
        flatness_ratio=round(
            float(reference.spectral_flatness / max(mine.spectral_flatness, 1e-12)), 3
        ),
        crest_db=round(reference.crest_factor_db - mine.crest_factor_db, 2),
    )


def average_profiles(profiles: list[ToneProfile]) -> ToneProfile:
    """Promedia varias referencias (p. ej. original + covers) en un único objetivo."""
    if not profiles:
        raise ValueError("Se necesita al menos una referencia.")
    if len(profiles) == 1:
        return profiles[0]
    names = profiles[0].band_levels_db.keys()
    return ToneProfile(
        duration_s=float(sum(p.duration_s for p in profiles)),
        active_ratio=float(np.mean([p.active_ratio for p in profiles])),
        band_levels_db={n: float(np.mean([p.band_levels_db[n] for p in profiles])) for n in names},
        spectral_centroid_hz=float(np.mean([p.spectral_centroid_hz for p in profiles])),
        spectral_flatness=float(np.exp(np.mean([np.log(p.spectral_flatness) for p in profiles]))),
        crest_factor_db=float(np.mean([p.crest_factor_db for p in profiles])),
    )
