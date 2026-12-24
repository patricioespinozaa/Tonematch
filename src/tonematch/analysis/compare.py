"""Difference between my profile and the references', with its uncertainty (v2, F0009).

Convention: every difference is `reference − mine` (positive = I am missing it). With
several references the median is used and their spread is added to the uncertainty: if the
covers do not agree on something, no change is suggested for it.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np

from tonematch.analysis import spectrum
from tonematch.analysis.effects import DELAY_LAGS_S, MOD_RATES_HZ
from tonematch.analysis.features import BANDS, ToneProfile
from tonematch.analysis.separated import combined_noise_db, low_end_is_masked

REGISTER_MISMATCH_SEMITONES = 5.0
LOW_BAND_PENALTY = 0.1
REGISTER_SIGMA_FACTOR = 2.0
MIN_VOICED_FOR_REGISTER = 0.3


@dataclass(frozen=True)
class ToneDiff:
    # Compatible with v0.2 (the interface uses them).
    band_db: dict[str, float]
    centroid_ratio: float
    flatness_ratio: float
    crest_db: float
    # v2: third-octave curve.
    curve_db: list[float] = field(default_factory=list)  # reference − mine, renormalized
    curve_sigma_db: list[float] = field(default_factory=list)  # uncertainty per band
    curve_weight: list[float] = field(default_factory=list)  # final weight (frequency × register)
    mine_curve_db: list[float] = field(default_factory=list)
    reference_curve_db: list[float] = field(default_factory=list)
    reference_spread_db: list[float] = field(default_factory=list)
    band_sigma_db: dict[str, float] = field(default_factory=dict)
    # Character.
    inharmonic_db: float | None = None
    richness_db: float | None = None
    f0_mine_hz: float | None = None
    level_range_db: float | None = None
    sustain_ratio: float | None = None  # ref decay / my decay (<1: the reference sustains more)
    attack_ms: float | None = None
    # Effects.
    reverb_mine_s: float | None = None
    reverb_ref_s: float | None = None
    delay_ms: float | None = None
    delay_strength: float = 0.0  # ref − mine autocorrelation at that delay time
    delay_ref_level: float = 0.0
    tremolo_hz: float | None = None
    tremolo_db: float = 0.0  # ref − mine depth
    pitch_mod_hz: float | None = None
    pitch_mod_cents: float = 0.0
    modulation_measured: bool = False
    register_mismatch: bool = False
    low_end_masked: bool = False  # the songs cover the low end of their guitars (B0003)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    def distance_db(self) -> float:
        """Tone distance: weighted RMS of the difference curve."""
        d, w = np.array(self.curve_db), np.array(self.curve_weight)
        if not len(d):
            return float(np.mean(np.abs(list(self.band_db.values()))))
        return float(np.sqrt(np.sum(w * d**2) / np.sum(w)))


def _median(values: list[float | None]) -> float | None:
    v = [x for x in values if x is not None]
    return float(np.median(v)) if v else None


def _register_weights(mine: ToneProfile, refs: list[ToneProfile]) -> tuple[np.ndarray, list[str]]:
    """Lower the weight of the bands below the lowest notes played."""
    weights = np.ones(len(spectrum.CENTERS_HZ))
    warnings: list[str] = []
    profiles = [mine, *refs]
    if any(p.f0_low_hz is None or p.voiced_ratio < MIN_VOICED_FOR_REGISTER for p in profiles):
        return weights, warnings
    lows = [p.f0_low_hz for p in profiles]
    gap = 12 * abs(np.log2(max(lows) / min(lows)))
    factor = 0.8  # same register: only what is clearly below the lowest note
    if gap > REGISTER_MISMATCH_SEMITONES:
        factor = 2.0
        warnings.append(
            f"Tocas en otro registro que la referencia (≈{gap:.0f} semitonos de diferencia en las "
            "notas graves): los graves no son comparables y se ignoran en gran parte. Para un "
            "resultado fiable, toca el mismo pasaje y en la misma octava."
        )
    cutoff = max(lows) * factor
    weights[spectrum.CENTERS_HZ < cutoff] = LOW_BAND_PENALTY
    return weights, warnings


def compare(mine: ToneProfile, refs: list[ToneProfile] | ToneProfile) -> ToneDiff:
    if isinstance(refs, ToneProfile):
        refs = [refs]
    if not refs:
        raise ValueError("Se necesita al menos una referencia.")

    # --- spectral curve ---
    ref_curves = np.array([r.curve_db for r in refs])
    ref_curve = np.median(ref_curves, axis=0)
    spread = ref_curves.std(axis=0, ddof=1) if len(refs) > 1 else np.zeros(ref_curves.shape[1])
    ref_noise = np.sqrt(
        np.mean(np.array([r.curve_noise_db for r in refs]) ** 2, axis=0) / len(refs)
    )
    separation = combined_noise_db(refs)
    sigma = np.sqrt(np.array(mine.curve_noise_db) ** 2 + ref_noise**2 + spread**2 + separation**2)

    reg_w, warnings = _register_weights(mine, refs)
    if warnings:  # different registers: the comparison is less reliable across the spectrum
        sigma = sigma * REGISTER_SIGMA_FACTOR
    weight = spectrum.FREQ_WEIGHT * reg_w
    diff = ref_curve - np.array(mine.curve_db)
    diff = diff - np.average(diff, weights=weight)

    if len(refs) > 1 and np.average(spread, weights=weight) > 2.0:
        warnings.append(
            "Las referencias difieren bastante entre sí: solo se sugiere lo que tienen en común."
        )

    # --- broad bands (interface) ---
    names = list(mine.band_levels_db)
    band_ref = {n: float(np.median([r.band_levels_db[n] for r in refs])) for n in names}
    band_diff = {n: round(band_ref[n] - mine.band_levels_db[n], 2) for n in names}
    band_sigma = {}
    for n, (lo, hi) in BANDS.items():
        sel = (spectrum.CENTERS_HZ >= lo) & (spectrum.CENTERS_HZ < hi)
        band_sigma[n] = (
            round(float(np.sqrt(np.mean(sigma[sel] ** 2)) / np.sqrt(max(sel.sum(), 1))), 2)
            if sel.any()
            else 1.0
        )

    # --- character ---
    def ref_med(attr):
        return _median([getattr(r, attr) for r in refs])

    def dyn_med(attr):
        return _median([getattr(r.dynamics, attr) if r.dynamics else None for r in refs])

    md = mine.dynamics
    inh_ref, inh_mine = ref_med("inharmonic_db"), mine.inharmonic_db
    voiced_ok = mine.voiced_ratio >= 0.5 and np.median([r.voiced_ratio for r in refs]) >= 0.5
    rich_ref = ref_med("harmonic_richness_db")
    rng_ref, rng_mine = dyn_med("level_range_db"), md.level_range_db if md else None
    sus_ref, sus_mine = dyn_med("sustain_decay_db_s"), md.sustain_decay_db_s if md else None
    atk_ref, atk_mine = dyn_med("attack_ms"), md.attack_ms if md else None

    # --- effects ---
    reverb_ref = _median([r.dynamics.reverb_s if r.dynamics else None for r in refs])
    reverb_mine = md.reverb_s if md else None

    ac = np.median([r.delay_autocorr for r in refs], axis=0) - np.array(mine.delay_autocorr)
    k = int(np.argmax(ac))
    ref_ac = float(np.median([r.delay_autocorr[k] for r in refs]))

    mod_refs = [r for r in refs if r.mod_notes]
    modulation_measured = bool(mod_refs) and mine.mod_notes > 0
    trem_hz = trem_db = pm_hz = pm_c = None
    if modulation_measured:
        amp = np.median([r.mod_amplitude_db for r in mod_refs], axis=0) - np.array(
            mine.mod_amplitude_db
        )
        pit = np.median([r.mod_pitch_cents for r in mod_refs], axis=0) - np.array(
            mine.mod_pitch_cents
        )
        ia, ip = int(np.argmax(amp)), int(np.argmax(pit))
        trem_hz, trem_db = float(MOD_RATES_HZ[ia]), float(amp[ia])
        pm_hz, pm_c = float(MOD_RATES_HZ[ip]), float(pit[ip])

    flat_ref = float(np.median([r.spectral_flatness for r in refs]))
    cen_ref = float(np.median([r.spectral_centroid_hz for r in refs]))
    crest_ref = float(np.median([r.crest_factor_db for r in refs]))

    return ToneDiff(
        band_db=band_diff,
        centroid_ratio=round(cen_ref / mine.spectral_centroid_hz, 3),
        flatness_ratio=round(flat_ref / max(mine.spectral_flatness, 1e-12), 3),
        crest_db=round(crest_ref - mine.crest_factor_db, 2),
        curve_db=[round(float(v), 2) for v in diff],
        curve_sigma_db=[round(float(v), 2) for v in sigma],
        curve_weight=[round(float(v), 3) for v in weight],
        mine_curve_db=[round(float(v), 2) for v in mine.curve_db],
        reference_curve_db=[round(float(v), 2) for v in ref_curve],
        reference_spread_db=[round(float(v), 2) for v in spread],
        band_sigma_db=band_sigma,
        inharmonic_db=(inh_ref - inh_mine)
        if (voiced_ok and inh_ref is not None and inh_mine is not None)
        else None,
        richness_db=(rich_ref - mine.harmonic_richness_db)
        if (voiced_ok and rich_ref is not None and mine.harmonic_richness_db is not None)
        else None,
        f0_mine_hz=mine.f0_median_hz,
        level_range_db=(rng_ref - rng_mine)
        if (rng_ref is not None and rng_mine is not None)
        else None,
        sustain_ratio=(sus_ref / sus_mine) if (sus_ref and sus_mine) else None,
        attack_ms=(atk_ref - atk_mine) if (atk_ref is not None and atk_mine is not None) else None,
        reverb_mine_s=reverb_mine,
        reverb_ref_s=reverb_ref,
        delay_ms=float(DELAY_LAGS_S[k] * 1000),
        delay_strength=float(ac[k]),
        delay_ref_level=ref_ac,
        tremolo_hz=trem_hz,
        tremolo_db=float(trem_db or 0.0),
        pitch_mod_hz=pm_hz,
        pitch_mod_cents=float(pm_c or 0.0),
        modulation_measured=modulation_measured,
        register_mismatch=bool(warnings) and "registro" in warnings[0],
        low_end_masked=low_end_is_masked(separation),
        warnings=warnings,
    )
