"""Tone profile of a guitar track (v2, F0009).

Gathers all the measurements: third-octave spectral curve with its noise, pitch, harmonic
measurements, dynamics per note and traces of effects. Everything is relative (it does not
depend on the volume of the recording).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from tonematch.analysis import spectrum
from tonematch.analysis.dynamics import Dynamics, analyze_dynamics, envelope_db
from tonematch.analysis.effects import modulation_depths, onset_autocorrelation
from tonematch.analysis.frames import (
    HOP,
    N_FFT,
    active_mask,
    frame_rms,
    frame_signal,
    power_spectra,
)
from tonematch.analysis.harmonics import harmonic_measures
from tonematch.analysis.pitch import yin

# Broad bands (compatible with v0.1/0.2; the interface uses them).
BANDS: dict[str, tuple[float, float]] = {
    "low": (80.0, 250.0),
    "low_mid": (250.0, 800.0),
    "mid": (800.0, 2000.0),
    "high_mid": (2000.0, 5000.0),
    "presence": (5000.0, 10000.0),
}
ANALYSIS_RANGE = (80.0, 10000.0)
# Guitar on an open input (F0006).
PLAYED_MIN_DB = -60.0  # RMS of a frame: below this there is nothing to measure
PLAYED_OVER_NOISE_DB = 6.0
LONG_PAUSE_S = 1.0


class AnalysisError(Exception):
    """The signal does not allow a reliable analysis (silence, too short…)."""


@dataclass(frozen=True)
class ToneProfile:
    duration_s: float
    active_ratio: float
    band_levels_db: dict[str, float]
    spectral_centroid_hz: float
    spectral_flatness: float
    crest_factor_db: float
    # v2
    curve_db: list[float] = field(default_factory=list)  # third-octave bands, normalized
    curve_noise_db: list[float] = field(default_factory=list)  # uncertainty per band
    # More uncertainty per band if the guitar was separated from a song; empty if it was not.
    separation_noise_db: list[float] = field(default_factory=list, repr=False)
    f0_median_hz: float | None = None
    f0_low_hz: float | None = None  # 10th percentile: low notes played
    voiced_ratio: float = 0.0
    harmonic_richness_db: float | None = None
    inharmonic_db: float | None = None
    dynamics: Dynamics | None = None
    delay_autocorr: list[float] = field(default_factory=list, repr=False)
    mod_amplitude_db: list[float] = field(default_factory=list, repr=False)
    mod_pitch_cents: list[float] = field(default_factory=list, repr=False)
    mod_notes: int = 0

    def to_dict(self, raw: bool = False) -> dict:
        d = {
            "duration_s": round(self.duration_s, 3),
            "active_ratio": round(self.active_ratio, 3),
            "band_levels_db": self.band_levels_db,
            "spectral_centroid_hz": self.spectral_centroid_hz,
            "spectral_flatness": self.spectral_flatness,
            "crest_factor_db": self.crest_factor_db,
            "curve_db": [round(v, 2) for v in self.curve_db],
            "curve_noise_db": [round(v, 2) for v in self.curve_noise_db],
            "f0_median_hz": self.f0_median_hz,
            "f0_low_hz": self.f0_low_hz,
            "voiced_ratio": round(self.voiced_ratio, 3),
            "harmonic_richness_db": self.harmonic_richness_db,
            "inharmonic_db": self.inharmonic_db,
            "dynamics": self.dynamics.to_dict() if self.dynamics else None,
        }
        if raw:
            d |= {
                "delay_autocorr": self.delay_autocorr,
                "mod_amplitude_db": self.mod_amplitude_db,
                "mod_pitch_cents": self.mod_pitch_cents,
                "mod_notes": self.mod_notes,
            }
        return d


def frame_level_db(samples: np.ndarray) -> np.ndarray:
    """Return the RMS level of each frame, in dB."""
    y = np.asarray(samples, dtype=np.float64)
    return 20 * np.log10(frame_rms(frame_signal(y, N_FFT, HOP)) + 1e-9)


def played_part(samples: np.ndarray, sample_rate: int, noise_db: float) -> tuple[np.ndarray, float]:
    """Return the audio without its long pauses, and how many seconds are above the noise.

    Meant for an open input, where the hum of the pedal goes on when nobody plays. `noise_db`
    is its level, measured without playing.
    """
    y = np.asarray(samples, dtype=np.float64)
    sounding = frame_level_db(y) > max(PLAYED_MIN_DB, noise_db + PLAYED_OVER_NOISE_DB)
    kept = np.ones(len(sounding), dtype=bool)
    # Short pauses stay: reverb and delay are measured in them.
    edges = np.flatnonzero(np.diff(np.concatenate([[0], ~sounding, [0]]).astype(int)))
    for start, end in edges.reshape(-1, 2):
        if (end - start) * HOP > LONG_PAUSE_S * sample_rate:
            kept[start:end] = False
    kept = np.repeat(kept, HOP)
    kept = np.pad(kept, (0, max(0, len(y) - len(kept))), mode="edge")[: len(y)]
    return y[kept], float(sounding.sum()) * HOP / sample_rate


def analyze(samples: np.ndarray, sample_rate: int) -> ToneProfile:
    y = np.asarray(samples, dtype=np.float64)
    if y.ndim != 1:
        raise AnalysisError("Se esperaba audio mono.")
    if not np.any(y):
        raise AnalysisError("La señal es silencio.")

    frames = frame_signal(y, N_FFT, HOP)
    rms = frame_rms(frames)
    active = active_mask(rms)
    if active.sum() < 3:
        raise AnalysisError("Muy poca señal útil (menos de 3 tramas activas).")

    power, freqs = power_spectra(frames, sample_rate)
    p_act = power[active]
    in_range = (freqs >= ANALYSIS_RANGE[0]) & (freqs < ANALYSIS_RANGE[1])
    mean_power = p_act.mean(axis=0)
    total = mean_power[in_range].sum()
    if total <= 0:
        raise AnalysisError("No hay energía entre 80 Hz y 10 kHz.")

    band_levels = {}
    for name, (lo, hi) in BANDS.items():
        mask = (freqs >= lo) & (freqs < hi)
        band_levels[name] = float(10 * np.log10(max(mean_power[mask].sum(), 1e-20) / total))

    p = mean_power[in_range]
    f = freqs[in_range]
    centroid = float((f * p).sum() / p.sum())
    flatness = float(np.exp(np.mean(np.log(p + 1e-20))) / (np.mean(p) + 1e-20))
    active_samples = frames[active].ravel()
    crest = float(20 * np.log10(np.abs(y).max() / max(np.sqrt(np.mean(active_samples**2)), 1e-12)))

    dynamics, onset_s = analyze_dynamics(y, sample_rate)
    bank = spectrum.filterbank(freqs)
    curve, noise = spectrum.spectral_curve(spectrum.band_db(p_act, bank), dynamics.notes)

    f0_act, _ = yin(frames[active], sample_rate)
    voiced = np.isfinite(f0_act)
    richness, inharm, _ = harmonic_measures(p_act, freqs, f0_act)

    env, dt = envelope_db(y, sample_rate)
    mod_amp, mod_pitch, mod_notes = modulation_depths(
        env, dt, power, freqs, HOP / sample_rate, active, onset_s
    )

    return ToneProfile(
        duration_s=len(y) / sample_rate,
        active_ratio=float(active.mean()),
        band_levels_db=band_levels,
        spectral_centroid_hz=centroid,
        spectral_flatness=flatness,
        crest_factor_db=crest,
        curve_db=[float(v) for v in curve],
        curve_noise_db=[float(v) for v in noise],
        f0_median_hz=float(np.median(f0_act[voiced])) if voiced.sum() >= 5 else None,
        f0_low_hz=float(np.percentile(f0_act[voiced], 10)) if voiced.sum() >= 5 else None,
        voiced_ratio=float(voiced.mean()),
        harmonic_richness_db=richness,
        inharmonic_db=inharm,
        dynamics=dynamics,
        delay_autocorr=[float(v) for v in onset_autocorrelation(env, dt)],
        mod_amplitude_db=[float(v) for v in mod_amp],
        mod_pitch_cents=[float(v) for v in mod_pitch],
        mod_notes=mod_notes,
    )
