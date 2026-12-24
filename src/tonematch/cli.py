"""Command line: `tonematch` and its subcommands."""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import asdict
from pathlib import Path
from typing import TextIO

from tonematch.advise.render import render_advice, render_preview
from tonematch.advise.request import NothingToPlan, printable
from tonematch.analysis.features import AnalysisError
from tonematch.audio.io import AudioLoadError
from tonematch.catalog.loader import UnknownName, load_catalog
from tonematch.recommend.calibration import DEFAULT_PATH, Calibration
from tonematch.recommend.eq_model import CONTROLS
from tonematch.report import to_json, to_markdown
from tonematch.separation.stem import SeparationError
from tonematch.service import (
    Segment,
    apply_to_song,
    create_song,
    export_guitar,
    list_songs,
    load_song,
    prepare_advice,
    profile_file,
    request_advice,
    run_comparison,
    song_start,
    validate_tab_file,
)
from tonematch.songs.io import DEFAULT_DIR, DIR_VARIABLE, sheet_path, songs_dir
from tonematch.songs.render import render_applied, render_issues, render_list, render_song

DIR_HELP = f"carpeta de las fichas (por defecto ${DIR_VARIABLE} o {DEFAULT_DIR})"


def _print(text: str, file: TextIO | None = None) -> None:
    """Print text that quotes a file: it can come from someone else, so nothing in it is obeyed."""
    print(printable(text), file=file)


def _calibration(args: argparse.Namespace) -> Calibration:
    if getattr(args, "no_calibration", False):
        return Calibration(profile=args.profile)
    return Calibration.load(args.calibration, profile=args.profile)


def cmd_analyze(args: argparse.Namespace) -> int:
    profile = profile_file(args.file, Segment(args.start, args.end))
    print(json.dumps(profile.to_dict(), indent=2, ensure_ascii=False))
    return 0


def cmd_separate(args: argparse.Namespace) -> int:
    song = Path(args.song)
    out = Path(args.out) if args.out else Path(f"{song.stem}-guitarra.wav")
    print(f"Separando la guitarra de {song.name}. Puede tardar varios minutos…", file=sys.stderr)
    export_guitar(song, out)
    print(f"Guitarra guardada en {out}")
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    if not args.reference and (args.ref_start is not None or args.ref_end is not None):
        raise ValueError(
            "--ref-start y --ref-end son para --reference. Con --mix usa --mix-start y --mix-end."
        )
    if not args.mix and (args.mix_start is not None or args.mix_end is not None):
        raise ValueError("--mix-start y --mix-end necesitan --mix.")
    if args.song_patch and not args.song:
        raise ValueError("--song-patch necesita --song.")
    song = song_start(args.song, args.song_patch, args.dir) if args.song else None
    if args.mix:
        print("Separando la guitarra. La primera vez tarda varios minutos…", file=sys.stderr)
    result = run_comparison(
        args.mine,
        args.reference,
        mine_segment=Segment(args.start, args.end),
        reference_segment=Segment(args.ref_start, args.ref_end),
        calibration=_calibration(args),
        patch=args.patch,
        song=song,
        mix_paths=args.mix,
        mix_segment=Segment(args.mix_start, args.mix_end),
    )
    sources = {"mine": args.mine, "reference": args.reference + args.mix}
    _print(to_markdown(result, sources))
    if args.json:
        Path(args.json).write_text(to_json(result, sources), encoding="utf-8")
        print(f"\nInforme JSON guardado en {args.json}")
        if song and result.suggestions:
            folder = ["--dir", args.dir] if args.dir else []
            words = ["tonematch", "song", "apply", args.song, *folder, "--report", args.json]
            command = " ".join(f'"{w}"' if " " in str(w) else str(w) for w in words)
            print(f"Para guardar en la ficha los cambios que apliques: {command} --changes 1")
    return 0


def cmd_calibrate(args: argparse.Namespace) -> int:
    curves = {}
    for item in args.take:
        path, sep, pos = item.rpartition("=")
        if not sep:
            raise ValueError(f"'{item}': usa archivo=posición, p. ej. bass30.wav=30")
        curves[float(pos.replace(",", "."))] = profile_file(
            path, Segment(args.start, args.end)
        ).curve_db
    cal = Calibration.load(args.calibration, profile=args.profile)
    estimate = cal.calibrate_sweep(args.control, curves)
    path = cal.save(args.calibration)
    print(
        f"{args.control}: {estimate:.2f} dB por cada 10 puntos en este barrido.".replace(
            ".", ",", 1
        )
    )
    print(
        f"Escala combinada: {cal.scales[args.control]:.2f} dB/10 puntos "
        f"({cal.observations[args.control]:.0f} observaciones). Guardado en {path}".replace(
            ".", ",", 1
        )
    )
    return 0


def cmd_catalog(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    print(f"{catalog.device} · firmware {catalog.firmware} · {len(catalog.effects)} efectos")
    if not args.name:
        for category in catalog.categories:
            names = [e.name for e in catalog.effects.values() if e.category == category]
            print(f"\n{category}: {', '.join(names)}")
        return 0
    name = args.name.strip().casefold()
    effects = [e for e in catalog.effects.values() if e.category == name]
    if not effects:
        try:
            effects = [catalog.find_effect(args.name)]
        except UnknownName as exc:
            raise ValueError(f"{exc} Categorías: {', '.join(catalog.categories)}.") from exc
    for effect in effects:
        extra = " · se instala desde Guitar Lab" if effect.guitar_lab else ""
        print(f"\n{effect.name} ({effect.category}){extra}")
        if effect.unconfirmed:
            print(f"  Sin confirmar: {effect.unconfirmed}")
        for p in effect.params:
            name = p.id if p.label in (None, p.id) else f"{p.id} ({p.label})"
            print(f"  {name}: {p.describe()}")
            if p.unconfirmed:
                print(f"    Sin confirmar: {p.unconfirmed}")
    return 0


def cmd_song_new(args: argparse.Namespace) -> int:
    path = create_song(args.slug, args.dir)
    print(f"Ficha creada en {path}\nEdítala y revísala con: tonematch song validate {path}")
    return 0


def cmd_song_list(args: argparse.Namespace) -> int:
    songs = list_songs(args.dir)
    if not songs:
        print(f"No hay fichas en {songs_dir(args.dir)}. Crea una con: tonematch song new <nombre>")
        return 0
    _print(render_list([(slug, result.song) for slug, result in songs if result.song]))
    for slug, result in songs:
        if not result.song:
            _print(f"{slug}: no es válida. Revísala con tonematch song validate.", sys.stderr)
    return 0


def cmd_song_show(args: argparse.Namespace) -> int:
    result = load_song(args.sheet, args.dir)
    if result.song is None:
        name = sheet_path(args.sheet, args.dir).name
        _print(render_issues(name, result.issues, None), sys.stderr)
        return 1
    _print(render_song(result.song))
    return 0


def cmd_song_validate(args: argparse.Namespace) -> int:
    results = [(sheet_path(s, args.dir), load_song(s, args.dir)) for s in args.sheet]
    if args.json:
        rows = [
            {
                "file": str(path),
                "level": issue.level,
                "rule": issue.rule,
                "path": issue.path,
                "message": issue.message,
            }
            for path, result in results
            for issue in result.issues
        ]
        _print(json.dumps(rows, indent=2, ensure_ascii=False))
    else:
        texts = [render_issues(path.name, r.issues, r.song) for path, r in results]
        _print("\n\n".join(texts))
    return 1 if any(result.errors for _, result in results) else 0


def cmd_advise(args: argparse.Namespace) -> int:
    song = None
    if args.song:
        result = load_song(args.song, args.dir)
        if result.song is None:
            name = sheet_path(args.song, args.dir).name
            _print(render_issues(name, result.issues, None), sys.stderr)
            return 1
        song = result.song
    try:
        request = prepare_advice(args.report, song, args.song_patch)
    except NothingToPlan as exc:
        print(f"{exc} No se envió nada.")
        return 0
    if args.dry_run:
        print(render_preview(request))
        return 0
    print("Enviando los datos a la API de Claude. Puede tardar unos minutos…", file=sys.stderr)
    advice, reply = request_advice(request)
    print(render_advice(advice, request, reply))
    return 0


def _printable(text: str) -> str:
    """Escape what could move the cursor or break the output: the text of a file is untrusted."""
    return "".join(
        c if c.isprintable() else c.encode("unicode_escape", "surrogatepass").decode() for c in text
    )


def cmd_tab_validate(args: argparse.Namespace) -> int:
    results = [(path, validate_tab_file(path)) for path in args.path]
    if args.json:
        report = [{"file": path, "errors": [asdict(e) for e in found]} for path, found in results]
        # `printable` escapes as JSON does, so it is still the same JSON.
        _print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for path, found in results:
            if not found:
                print(f"{path}: válida")
                continue
            print(f"{path}: {len(found)} {'error' if len(found) == 1 else 'errores'}")
            for error in found:
                print(f"  {_printable(str(error))}")
    return 1 if any(found for _, found in results) else 0


def _knob(text: str) -> tuple[str, float]:
    name, _, value = text.rpartition("=")
    try:
        number = float(value.replace(",", "."))
    except ValueError:
        number = math.nan
    if not name.strip() or not math.isfinite(number):
        raise ValueError(f"'{text}': --amp espera Perilla=valor, p. ej. --amp Bass=6")
    return name.strip(), number


def cmd_song_apply(args: argparse.Namespace) -> int:
    amp = dict(_knob(item) for item in args.amp or [])
    if bool(args.report) != bool(args.changes) or not (args.report or amp):
        raise ValueError("Indica --report con --changes, --amp o las tres opciones.")
    report = None
    if args.report:
        try:
            report = json.loads(Path(args.report).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError(f"No se pudo leer el informe {args.report}: {exc}") from exc
    result = apply_to_song(
        args.sheet,
        report=report,
        numbers=args.changes,
        amp=amp,
        patch_id=args.song_patch,
        folder=args.dir,
    )
    _print(render_applied(sheet_path(args.sheet, args.dir).name, result.saved, result.skipped))
    return 0


def cmd_evaluate(args: argparse.Namespace) -> int:
    from tonematch.evaluation.run import main as run_eval

    return run_eval(args.json)


def cmd_serve(args: argparse.Namespace) -> int:
    from tonematch.web.server import serve

    try:
        serve(
            port=args.port,
            open_browser=not args.no_browser,
            calibration_path=args.calibration,
            profile=args.profile,
        )
    except OSError as exc:
        print(
            f"Error: no se pudo abrir el puerto {args.port} ({exc}). Prueba con --port 8766.",
            file=sys.stderr,
        )
        return 2
    return 0


def _add_calibration_args(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--calibration",
        type=Path,
        default=None,
        help=f"archivo de calibración (por defecto {DEFAULT_PATH})",
    )
    p.add_argument(
        "--profile",
        default="default",
        help="perfil de calibración, p. ej. el nombre del amplificador del patch",
    )


def _add_song_parser(sub: argparse._SubParsersAction) -> None:
    song = sub.add_parser("song", help="Guarda y revisa cómo sonar como una canción (fichas).")
    commands = song.add_subparsers(dest="song_command", required=True)
    folder = argparse.ArgumentParser(add_help=False)
    folder.add_argument("--dir", help=DIR_HELP)

    n = commands.add_parser("new", parents=[folder], help="Crea una ficha desde la plantilla.")
    n.add_argument("slug", help="nombre en minúsculas y con guiones, p. ej. r-u-mine")
    n.set_defaults(func=cmd_song_new)

    ls = commands.add_parser("list", parents=[folder], help="Lista tus fichas.")
    ls.set_defaults(func=cmd_song_list)

    w = commands.add_parser("show", parents=[folder], help="Muestra una ficha en Markdown.")
    w.add_argument("sheet", help="nombre de la ficha o ruta del archivo")
    w.set_defaults(func=cmd_song_show)

    a = commands.add_parser(
        "apply", parents=[folder], help="Guarda en la ficha los cambios que aplicaste."
    )
    a.add_argument("sheet", help="nombre de la ficha o ruta del archivo")
    a.add_argument("--report", help="informe JSON de compare --song")
    a.add_argument(
        "--changes", type=int, nargs="+", help="números de los cambios que aplicaste, p. ej. 1 3"
    )
    a.add_argument(
        "--amp", action="append", help="posición nueva de una perilla del ampli, p. ej. Bass=6"
    )
    a.add_argument("--song-patch", help="id del patch, si la ficha tiene varios y no hay informe")
    a.set_defaults(func=cmd_song_apply)

    v = commands.add_parser("validate", parents=[folder], help="Busca errores y malos armados.")
    v.add_argument("sheet", nargs="+", help="nombres de fichas o rutas de archivos")
    v.add_argument("--json", action="store_true", help="mostrar el resultado en JSON")
    v.set_defaults(func=cmd_song_validate)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tonematch", description="Compara tu tono de guitarra con una referencia."
    )
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("analyze", help="Muestra el perfil tonal de un archivo.")
    a.add_argument("file")
    a.add_argument("--start", type=float, help="segundo de inicio")
    a.add_argument("--end", type=float, help="segundo de fin")
    a.set_defaults(func=cmd_analyze)

    c = sub.add_parser("compare", help="Compara tu grabación con una o más referencias.")
    c.add_argument("--mine", required=True, help="tu grabación (guitarra sola)")
    c.add_argument(
        "--reference",
        nargs="+",
        default=[],
        help="guitarra aislada del original y/o covers (se combinan con la mediana)",
    )
    c.add_argument(
        "--mix",
        nargs="+",
        default=[],
        help="canción completa: separa su guitarra y la usa como referencia (requiere Demucs)",
    )
    c.add_argument("--start", type=float, help="inicio en tu grabación (s)")
    c.add_argument("--end", type=float, help="fin en tu grabación (s)")
    c.add_argument("--ref-start", type=float, help="inicio en las referencias (s)")
    c.add_argument("--ref-end", type=float, help="fin en las referencias (s)")
    c.add_argument("--mix-start", type=float, help="inicio en las canciones (s)")
    c.add_argument("--mix-end", type=float, help="fin en las canciones (s)")
    c.add_argument(
        "--patch",
        help='bloques de tu patch en orden, p. ej. "NYC Muff: Sustain=70, Tone=58 > ZNR"',
    )
    c.add_argument(
        "--song", help="ficha de la canción: su patch es el punto de partida (nombre o ruta)"
    )
    c.add_argument("--song-patch", help="id del patch de la ficha, si tiene varios")
    c.add_argument("--dir", help=DIR_HELP)
    c.add_argument("--json", help="ruta donde guardar el informe JSON")
    c.add_argument("--no-calibration", action="store_true", help="usar las escalas por defecto")
    _add_calibration_args(c)
    c.set_defaults(func=cmd_compare)

    x = sub.add_parser("separate", help="Separa la guitarra de una canción (requiere Demucs).")
    x.add_argument("song", help="canción completa")
    x.add_argument("--out", help="archivo WAV o FLAC (por defecto <canción>-guitarra.wav)")
    x.set_defaults(func=cmd_separate)

    k = sub.add_parser("calibrate", help="Mide cuánto mueve una perilla de tu equipo (barrido).")
    k.add_argument("--control", required=True, choices=CONTROLS)
    k.add_argument(
        "--take",
        required=True,
        action="append",
        help="archivo=posición de la perilla (0-100); repetir 2 o más veces",
    )
    k.add_argument("--start", type=float, help="inicio del fragmento (s)")
    k.add_argument("--end", type=float, help="fin del fragmento (s)")
    _add_calibration_args(k)
    k.set_defaults(func=cmd_calibrate)

    g = sub.add_parser("catalog", help="Muestra los efectos del pedal, sus parámetros y rangos.")
    g.add_argument("name", nargs="?", help="efecto o categoría, p. ej. 'NYC Muff' o drive")
    g.set_defaults(func=cmd_catalog)

    _add_song_parser(sub)

    v = sub.add_parser(
        "advise",
        help="Pide a un LLM un plan a partir del informe (envía datos a Anthropic; tiene costo).",
    )
    v.add_argument("report", help="informe JSON de compare --json o descargado de la web")
    v.add_argument("--song", help="ficha de la canción: nombre o ruta")
    v.add_argument("--song-patch", help="patch de la ficha, si tiene varios (su id)")
    v.add_argument("--dir", help=f"carpeta de las fichas (por defecto ${DIR_VARIABLE})")
    v.add_argument("--dry-run", action="store_true", help="mostrar qué se enviaría, sin enviarlo")
    v.set_defaults(func=cmd_advise)

    t = sub.add_parser("tab", help="Tablaturas para practicar.")
    tab_sub = t.add_subparsers(dest="tab_command", required=True)
    v = tab_sub.add_parser("validate", help="Revisa el formato de una o más tabs.")
    v.add_argument("path", nargs="+", help="archivo .json de la tab")
    v.add_argument("--json", action="store_true", help="mostrar los errores en JSON")
    v.set_defaults(func=cmd_tab_validate)

    e = sub.add_parser("evaluate", help="Ejecuta la evaluación con respuesta conocida.")
    e.add_argument("--json", help="guardar resultados en JSON")
    e.set_defaults(func=cmd_evaluate)

    s = sub.add_parser("serve", help="Abre la interfaz web local en el navegador.")
    s.add_argument("--port", type=int, default=8765, help="puerto local (por defecto 8765)")
    s.add_argument(
        "--no-browser", action="store_true", help="no abrir el navegador automáticamente"
    )
    _add_calibration_args(s)
    s.set_defaults(func=cmd_serve)
    return p


def main(argv: list[str] | None = None) -> int:
    # Redirected output on Windows uses an encoding without characters such as "→".
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (AudioLoadError, AnalysisError, SeparationError, ValueError) as exc:
        _print(f"Error: {exc}", sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
