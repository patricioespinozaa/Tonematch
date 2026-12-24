"""Use cases shared by the CLI, the web and the evaluation: compare, sheets, advice and tabs."""

from __future__ import annotations

import itertools
import json
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from tonematch.advise.check import Advice, check_reply
from tonematch.advise.client import Reply, send
from tonematch.advise.request import AdviceError, AdviceRequest, build_request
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
from tonematch.analysis.separated import analyze_separated
from tonematch.audio.io import DEFAULT_SAMPLE_RATE, AudioLoadError, load_audio, resample
from tonematch.catalog.loader import Catalog, load_catalog
from tonematch.catalog.patch import PatchBlock, parse_patch
from tonematch.recommend.calibration import Calibration
from tonematch.recommend.device import DeviceTarget, map_to_device
from tonematch.recommend.engine import Recommendation, Suggestion, recommend
from tonematch.separation import cache, demucs
from tonematch.separation.stem import SeparationError
from tonematch.songs.apply import Applied, ApplyError, apply_changes, pick_patch, set_amp, to_patch
from tonematch.songs.io import (
    SongFileError,
    create_sheet,
    parse_sheet,
    read_sheet,
    read_text,
    save_sheet,
    sheet_files,
    sheet_path,
    slug_for,
    text_version,
)
from tonematch.songs.lint import lint_song
from tonematch.songs.model import Issue, Song, read_song
from tonematch.tabs import schema
from tonematch.tabs.files import TabReadError, read_tab
from tonematch.tabs.schema import TabError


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

# Level of the separated guitar against the song. Lower means that there is no guitar and
# only the leftovers of the model remain. Measured with htdemucs_6s (F0003): leftovers at -38 dB
# or less, guitars at -14 dB or more.
MIN_GUITAR_DB = -30.0
SILENCE_DBFS = -70.0  # a range of the song below this level has nothing to compare
EXPORT_SUFFIXES = {".wav", ".flac"}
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


def separate_song(path: str | Path, cache_dir: Path | None = None) -> Path:
    """Return the path of the guitar of a full song, separating it only the first time.

    `cache_dir` is `~/.tonematch/separated` by default. Raises `SeparationError`.
    """
    return cache.get_or_separate(Path(path), demucs.MODEL, demucs.separate_guitar, cache_dir)


def export_guitar(song: str | Path, out: str | Path, cache_dir: Path | None = None) -> None:
    """Write the guitar of `song` to `out`, a WAV or FLAC file.

    Raises `ValueError` if `out` has another format or is the song itself, before separating.
    """
    song, out = Path(song), Path(out)
    if out.suffix.lower() not in EXPORT_SUFFIXES:
        raise ValueError(f"{out.name}: la salida debe ser WAV o FLAC.")
    if out.resolve() == song.resolve() or (out.exists() and song.exists() and out.samefile(song)):
        raise ValueError("La salida es la propia canción. Elige otro nombre con --out.")
    cache.export(separate_song(song, cache_dir), out)


def _level_db(samples: np.ndarray) -> float:
    """RMS level in dBFS, without the constant offset that Demucs copies to every track."""
    rms = float(np.std(samples, dtype=np.float64))
    return 20 * float(np.log10(max(rms, 1e-9)))


def _load_mix(path: str | Path, segment: Segment) -> np.ndarray:
    """Samples of a whole song in `segment`. Raises `SeparationError` if it is silent."""
    samples = load_audio(path, start_s=segment.start_s, end_s=segment.end_s).samples
    if not _level_db(samples) >= SILENCE_DBFS:  # also true for NaN
        raise SeparationError(f"{Path(path).name}: ese tramo está en silencio. Prueba con otro.")
    return samples


def _profile_song(
    path: str | Path, segment: Segment, mix: np.ndarray, cache_dir: Path | None
) -> ToneProfile:
    """Profile the guitar of a song. `mix` is the whole song in `segment`."""
    guitar, name = separate_song(path, cache_dir), Path(path).name
    try:
        audio = load_audio(guitar, start_s=segment.start_s, end_s=segment.end_s)
    except AudioLoadError as exc:  # name the song, not the cached file
        raise AudioLoadError(str(exc).replace(guitar.name, name, 1)) from exc
    if _level_db(audio.samples) - _level_db(mix) < MIN_GUITAR_DB:
        raise SeparationError(
            f"{name}: Demucs casi no encontró guitarra en ese tramo. Prueba con otro."
        )
    try:
        return analyze_separated(audio.samples, mix, audio.sample_rate)
    except AnalysisError as exc:
        raise AnalysisError(f"{name}: {exc}") from exc


def _separation_note(mix_paths: Sequence[str | Path]) -> str:
    names = ", ".join(Path(p).name for p in mix_paths)
    return (
        f"La guitarra de {names} se separó de la mezcla con {demucs.MODEL}. Puede conservar "
        "restos de otros instrumentos y perder graves o brillo: confirma de oído los cambios "
        "de EQ, sobre todo los de Bass."
    )


def read_patch(text: str | None) -> list[PatchBlock] | None:
    """Patch written by the user; empty means that none was given."""
    return parse_patch(text, load_catalog()) if text and text.strip() else None


def _start_blocks(patch: str | None, song: SongStart | None) -> list[PatchBlock] | None:
    """Patch to start from: the text or the one of a sheet. Raises `ValueError` if both are given."""
    blocks = read_patch(patch)
    if song and blocks:
        raise ValueError("Indica tu patch o una ficha, no las dos cosas.")
    return song.blocks if song else blocks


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
    mix: np.ndarray | None = None,
) -> ComparisonResult:
    """Compare samples. With `mix`, every reference is a guitar separated from that song."""
    if not refs:
        raise ValueError("Se necesita al menos una referencia.")
    profiles = [
        analyze(r, sample_rate) if mix is None else analyze_separated(r, mix, sample_rate)
        for r in refs
    ]
    return _finish(analyze(mine, sample_rate), profiles, calibration, learn)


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
    blocks = _start_blocks(patch, song)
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
    mix_paths: Sequence[str | Path] = (),
    mix_segment: Segment = FULL_SEGMENT,
    cache_dir: Path | None = None,
) -> ComparisonResult:
    """Analyze your recording and the references, compare them and generate suggestions.

    `reference_segment` applies to every reference. `reference_segments` gives one range per
    reference, in the same order, and takes priority; it raises `ValueError` if the counts differ.

    `mix_paths` are full songs: their guitar is separated and used as one more reference,
    after `reference_paths`. `mix_segment` applies only to them, because a song and a cover
    do not share a timeline. They can raise `SeparationError`.

    `patch` is the patch text (see `catalog/patch.py`) and `song` the patch of a sheet (see
    `song_start`); only one of them can be given. Raises `PatchError` if it cannot be
    understood, and `AudioLoadError` or `AnalysisError` if a file is not usable.
    """
    if not reference_paths and not mix_paths:
        raise ValueError("Se necesita al menos una referencia o una canción.")
    segments = (
        [reference_segment] * len(reference_paths)
        if reference_segments is None
        else reference_segments
    )
    if len(segments) != len(reference_paths):
        raise ValueError("Se necesita un tramo por referencia.")
    # Before the analysis: a typo fails right away.
    blocks = _start_blocks(patch, song)
    # Separating takes minutes, so everything that can fail quickly goes first.
    mixes = [_load_mix(p, mix_segment) for p in mix_paths]
    mine = profile_file(mine_path, mine_segment)
    refs = [profile_file(p, s) for p, s in zip(reference_paths, segments, strict=True)]
    refs += [
        _profile_song(path, mix_segment, mix, cache_dir)
        for path, mix in zip(mix_paths, mixes, strict=True)
    ]
    result = _finish(mine, refs, calibration, learn, blocks)
    result.song = song
    if mix_paths:
        result.recommendation.notes.append(_separation_note(mix_paths))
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


def add_song(title: str, artist: str, folder: str | Path | None = None) -> Path:
    """Create the sheet of a song, named after its title. Raises `SongFileError`.

    If another song already has that name, the new one includes the artist, or a
    number if the artist has no Latin letters.
    """
    title, artist = title.strip(), artist.strip()
    if not title or not artist:
        raise SongFileError("Escribe el título y el artista.")
    if not slug_for(title):
        raise SongFileError(
            f"El título '{title}' necesita alguna letra de la A a la Z o un número."
        )
    slug = next(
        name for name in _song_names(title, artist) if not _is_another(name, title, artist, folder)
    )
    return create_sheet(slug, folder, {"title": title, "artist": artist})


def _song_names(title: str, artist: str) -> Iterator[str]:
    slug, by = slug_for(title), slug_for(artist)
    yield slug
    if by:
        yield f"{slug}-{by}"
    yield from (f"{slug}-{n}" for n in itertools.count(2))


def _is_another(slug: str, title: str, artist: str, folder: str | Path | None) -> bool:
    """Tell whether the name is taken by a song with another title or artist."""
    if not sheet_path(slug, folder).exists():
        return False
    song = load_song(slug, folder).song
    wanted = (title.casefold(), artist.casefold())
    return song is not None and (song.title.casefold(), song.artist.casefold()) != wanted


@dataclass(frozen=True)
class OpenSong:
    """A sheet open to see it or edit it: its text, what it says and which version it is."""

    text: str
    version: str
    result: ValidationResult


def open_song(path: Path) -> OpenSong:
    """Read a sheet, valid or not. Raises `SongFileError` only if the file cannot be read."""
    text = read_text(path)
    return OpenSong(text, text_version(text), _validate_text(text, path.name))


def edit_song(path: Path, text: str, version: str) -> ValidationResult:
    """Replace a sheet with the edited text, and keep the previous one in a `.bak` file.

    If the text has errors, nothing is written and `song` is None. `version` is the one the
    edit started from: raises `SongFileError` if the file is no longer that one.
    """
    if text_version(read_text(path)) != version:
        raise SongFileError(
            "La ficha cambió en el disco después de que la abriste, así que no guardé nada. "
            "Copia tu texto, descarta la edición y vuelve a editarla."
        )
    result = _validate_text(text, path.name)
    if result.song is not None:
        save_sheet(path, parse_sheet(text, path.name))
    return result


def _validate_text(text: str, name: str) -> ValidationResult:
    try:
        return validate_song(parse_sheet(text, name))
    except SongFileError as exc:
        return ValidationResult(None, [Issue("error", "(archivo)", str(exc))])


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


def validate_tab(data: Any) -> list[TabError]:
    """Return the problems of a practice tab; empty if it is valid."""
    return schema.validate_tab(data)


def validate_tab_file(path: str | Path) -> list[TabError]:
    """Like `validate_tab`, for a file. One that cannot be read gives one error without a path."""
    try:
        return validate_tab(read_tab(path))
    except TabReadError as exc:
        return [TabError("", str(exc))]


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
