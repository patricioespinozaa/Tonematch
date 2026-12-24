"""Evaluation cases with known answers.

Each case builds "my take" and one or more references with the same synthetic guitar and
known patches, and declares what should be suggested and what should not.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from tonematch.evaluation.fx import Amp, eq
from tonematch.evaluation.synth import SR, performance

EQ_CONTROLS = {"bass", "middle", "treble", "presence"}
ALL_CONTROLS = EQ_CONTROLS | {"gain", "compressor", "graphic_eq", "reverb", "delay", "modulation"}
DB_PER_10_POINTS = 1.5  # same convention as the default calibration
TAKE_SECONDS = 12.0  # short but realistic passage (20-60 s are recommended)


@dataclass(frozen=True)
class Case:
    name: str
    description: str
    mine: Amp
    refs: tuple[Amp, ...]
    pattern: str = "riff"
    ref_transpose: int = 0
    expect: dict[str, str] = field(
        default_factory=dict
    )  # control_id -> "subir"/"bajar" (raise/lower)
    allow: frozenset[str] = frozenset()  # tolerated extras
    eq_truth_db: dict[str, float] = field(default_factory=dict)  # to measure the error in points
    effect_truth: dict[str, float] = field(default_factory=dict)  # e.g. {"delay_ms": 375}
    seconds: float | None = None  # length of the take (None = TAKE_SECONDS)
    known_limit: str | None = None  # documented limitation: does not count as a failure
    # The reference is a guitar separated from a song (B0003).
    bass_line_db: float | None = None  # level of the bass of the song over the guitar
    lost_bass_db: float = 0.0  # low end that the separation gave to the bass
    leaked_bass: float = 0.0  # part of the energy of the bass that stayed in the guitar

    def render(self, seconds: float | None = None) -> tuple[np.ndarray, list[np.ndarray]]:
        seconds = seconds or self.seconds or TAKE_SECONDS
        mine = self.mine(performance(self.pattern, seed=1, seconds=seconds))
        refs = [
            amp(
                performance(
                    self.pattern, seed=10 + i, transpose=self.ref_transpose, seconds=seconds
                )
            )
            for i, amp in enumerate(self.refs)
        ]
        return mine, [self._separate(r) for r in refs]

    def _separate(self, guitar: np.ndarray) -> np.ndarray:
        """Add the errors of the separation to a guitar."""
        if self.lost_bass_db:
            guitar = eq(guitar, "lowshelf", 150, self.lost_bass_db, 0.7)
        if self.leaked_bass:
            guitar = guitar + np.sqrt(self.leaked_bass) * self._bass_line(guitar)
        return guitar

    def _bass_line(self, guitar: np.ndarray) -> np.ndarray:
        seconds = len(guitar) / SR
        bass = performance("riff", seed=20, transpose=-12, seconds=seconds, brightness=0.1)
        return 10 ** (self.bass_line_db / 20) * np.std(guitar) / np.std(bass) * bass

    def mix(self, refs: list[np.ndarray]) -> np.ndarray | None:
        """The song that the references were separated from, or None if they were not."""
        if self.bass_line_db is None:
            return None
        # The part of the bass that is already in the guitar is not added twice.
        return refs[0] + (1 - np.sqrt(self.leaked_bass)) * self._bass_line(refs[0])

    @property
    def forbidden(self) -> set[str]:
        return ALL_CONTROLS - set(self.expect) - set(self.allow)

    def truth_points(self, control: str) -> float:
        return float(np.clip(self.eq_truth_db.get(control, 0.0) / DB_PER_10_POINTS * 10, -40, 40))


BASE = Amp(drive_db=6)
EQ_AFTER_DRIVE = frozenset(EQ_CONTROLS | {"graphic_eq", "compressor"})

CASES: list[Case] = [
    Case(
        "eq_middle_up",
        "Referencia con +6 dB de medios",
        BASE,
        (Amp(drive_db=6, middle_db=6),),
        expect={"middle": "subir"},
        allow=frozenset({"graphic_eq"}),
        eq_truth_db={"middle": 6},
    ),
    Case(
        "eq_bass_down",
        "Referencia con −6 dB de graves (tomas de 24 s)",
        BASE,
        (Amp(drive_db=6, bass_db=-6),),
        seconds=24,
        expect={"bass": "bajar"},
        allow=frozenset({"graphic_eq"}),
        eq_truth_db={"bass": -6},
    ),
    Case(
        "eq_bass_down_short",
        "Referencia con −6 dB de graves (tomas de 12 s)",
        BASE,
        (Amp(drive_db=6, bass_db=-6),),
        expect={"bass": "bajar"},
        allow=frozenset({"graphic_eq"}),
        eq_truth_db={"bass": -6},
        known_limit="Con 12 s, la variación entre tomas por debajo de 250 Hz es del mismo orden "
        "que un shelf de −6 dB: no se sugiere nada (evidencia ≈ 1,9 σ). Con 24 s sí.",
    ),
    Case(
        "eq_treble_up",
        "Referencia con +6 dB de agudos",
        BASE,
        (Amp(drive_db=6, treble_db=6),),
        expect={"treble": "subir"},
        allow=frozenset({"graphic_eq", "presence"}),
        eq_truth_db={"treble": 6},
    ),
    Case(
        "eq_presence_down",
        "Referencia con −6 dB de presencia",
        BASE,
        (Amp(drive_db=6, presence_db=-6),),
        expect={"presence": "bajar"},
        allow=frozenset({"graphic_eq", "treble"}),
        eq_truth_db={"presence": -6},
    ),
    Case(
        "eq_combo",
        "Referencia con +4,5 dB de graves y −4,5 dB de agudos",
        BASE,
        (Amp(drive_db=6, bass_db=4.5, treble_db=-4.5),),
        expect={"bass": "subir", "treble": "bajar"},
        allow=frozenset({"graphic_eq", "presence"}),
        eq_truth_db={"bass": 4.5, "treble": -4.5},
    ),
    Case(
        "drive_up",
        "Referencia mucho más saturada (riff)",
        Amp(drive_db=3),
        (Amp(drive_db=24),),
        expect={"gain": "subir"},
        allow=EQ_AFTER_DRIVE,
    ),
    Case(
        "drive_down",
        "Referencia mucho más limpia (riff)",
        Amp(drive_db=24),
        (Amp(drive_db=3),),
        expect={"gain": "bajar"},
        allow=EQ_AFTER_DRIVE,
    ),
    Case(
        "drive_up_chords",
        "Referencia más saturada (acordes)",
        Amp(drive_db=3),
        (Amp(drive_db=24),),
        pattern="chords",
        expect={"gain": "subir"},
        allow=EQ_AFTER_DRIVE,
    ),
    Case(
        "compression",
        "Referencia con compresor",
        BASE,
        (Amp(drive_db=6, comp=True),),
        pattern="staccato",
        expect={"compressor": "subir"},
        allow=frozenset({"graphic_eq"}),
    ),
    Case(
        "reverb_more",
        "Referencia con reverb de 1,8 s (staccato)",
        BASE,
        (Amp(drive_db=6, reverb_rt60=1.8),),
        pattern="staccato",
        expect={"reverb": "subir"},
        allow=frozenset({"graphic_eq", "compressor"}),
        effect_truth={"reverb_s": 1.8},
    ),
    Case(
        "delay",
        "Referencia con delay de 375 ms",
        BASE,
        (Amp(drive_db=6, delay_ms=375),),
        pattern="staccato",
        expect={"delay": "subir"},
        allow=frozenset({"graphic_eq", "reverb", "compressor"}),
        effect_truth={"delay_ms": 375},
    ),
    Case(
        "delay_legato",
        "Delay de 375 ms con riff ligado (notas cada 250 ms)",
        BASE,
        (Amp(drive_db=6, delay_ms=375),),
        expect={"delay": "subir"},
        allow=frozenset(EQ_CONTROLS | {"graphic_eq", "reverb", "compressor"}),
        known_limit="Las repeticiones quedan tapadas por las notas siguientes: la autocorrelación de "
        "ataques no se distingue del ritmo del riff. Hace falta espacio entre notas.",
    ),
    Case(
        "delay_with_reverb",
        "Delay de 375 ms junto con reverb de 1,8 s (staccato)",
        BASE,
        (Amp(drive_db=6, delay_ms=375, reverb_rt60=1.8),),
        pattern="staccato",
        expect={"delay": "subir", "reverb": "subir"},
        allow=frozenset(EQ_CONTROLS | {"graphic_eq", "compressor"}),
        known_limit="La reverb larga suaviza los ataques de las repeticiones: el pico aparece en el "
        "retardo correcto pero con fuerza ≈ 0,12 (umbral 0,25). La reverb sí se detecta.",
    ),
    Case(
        "tremolo",
        "Referencia con trémolo a 5 Hz (acordes sostenidos)",
        BASE,
        (Amp(drive_db=6, tremolo_hz=5),),
        pattern="sustained",
        expect={"modulation": "subir"},
        allow=frozenset({"graphic_eq", "compressor"}),
        effect_truth={"modulation_hz": 5},
    ),
    Case(
        "chorus",
        "Referencia con chorus a 1 Hz (acordes sostenidos)",
        BASE,
        (Amp(drive_db=6, chorus_hz=1.0),),
        pattern="sustained",
        expect={"modulation": "subir"},
        allow=frozenset(EQ_CONTROLS | {"graphic_eq"}),
    ),
    Case("same_tone_other_take", "Mismo patch, otra toma: no debe sugerir nada", BASE, (BASE,)),
    Case(
        "same_tone_other_octave",
        "Mismo patch, una octava más arriba: no debe tocar la EQ",
        BASE,
        (BASE,),
        ref_transpose=12,
        allow=frozenset({"graphic_eq"}),
    ),
    Case(
        "same_tone_chords",
        "Mismo patch con acordes, otra toma: no debe sugerir nada",
        BASE,
        (BASE,),
        pattern="chords",
    ),
    Case(
        "same_tone_staccato",
        "Mismo patch seco con notas cortas (tomas de 30 s): no debe sugerir nada",
        BASE,
        (BASE,),
        pattern="staccato",
        seconds=30,
    ),
    Case(
        "refs_disagree",
        "Dos referencias coinciden en +6 dB de medios y discrepan en agudos",
        BASE,
        (Amp(drive_db=6, middle_db=6, treble_db=5), Amp(drive_db=6, middle_db=6, treble_db=-5)),
        expect={"middle": "subir"},
        allow=frozenset({"graphic_eq", "presence"}),
        eq_truth_db={"middle": 6},
    ),
    Case(
        "song_same_tone",
        "Mismo patch, separado de una canción cuyo bajo se llevó 6 dB de graves",
        BASE,
        (BASE,),
        seconds=24,
        bass_line_db=6,
        lost_bass_db=-6,
    ),
    Case(
        "song_leaked_bass",
        "Mismo patch, separado de una canción cuyo bajo dejó un 0,5 % de su energía en la guitarra",
        BASE,
        (BASE,),
        seconds=24,
        bass_line_db=13,
        leaked_bass=0.005,
    ),
    Case(
        "song_several",
        "Mismo patch, separado de tres canciones que perdieron 6 dB de graves",
        BASE,
        (BASE, BASE, BASE),
        seconds=24,
        bass_line_db=8,
        lost_bass_db=-6,
    ),
    Case(
        "song_middle_up",
        "Lo mismo, con +6 dB de medios: el cambio real se mantiene",
        BASE,
        (Amp(drive_db=6, middle_db=6),),
        seconds=24,
        expect={"middle": "subir"},
        allow=frozenset({"graphic_eq"}),
        eq_truth_db={"middle": 6},
        bass_line_db=6,
        lost_bass_db=-6,
    ),
    Case(
        "song_bass_down",
        "Referencia con −6 dB de graves, separada de una canción con el bajo suave",
        BASE,
        (Amp(drive_db=6, bass_db=-6),),
        seconds=24,
        expect={"bass": "bajar"},
        allow=frozenset({"graphic_eq"}),
        eq_truth_db={"bass": -6},
        bass_line_db=-20,
    ),
    Case(
        "song_bass_down_masked",
        "Referencia con −6 dB de graves, separada de una canción con el bajo fuerte",
        BASE,
        (Amp(drive_db=6, bass_db=-6),),
        seconds=24,
        expect={"bass": "bajar"},
        allow=frozenset({"graphic_eq"}),
        bass_line_db=6,
        known_limit="El bajo tapa los graves de la guitarra: un cambio real de Bass no se distingue "
        "de lo que pierde la separación (song_same_tone). El informe lo dice.",
    ),
]
