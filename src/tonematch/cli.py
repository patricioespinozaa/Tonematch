"""Línea de comandos: `tonematch analyze`, `tonematch compare` y `tonematch serve`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from tonematch.analysis.features import AnalysisError
from tonematch.audio.io import AudioLoadError
from tonematch.report import to_json, to_markdown
from tonematch.service import Segment, profile_file, run_comparison


def cmd_analyze(args: argparse.Namespace) -> int:
    profile = profile_file(args.file, Segment(args.start, args.end))
    print(json.dumps(profile.to_dict(), indent=2, ensure_ascii=False))
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    result = run_comparison(
        args.mine,
        args.reference,
        mine_segment=Segment(args.start, args.end),
        reference_segment=Segment(args.ref_start, args.ref_end),
    )
    sources = {"mine": args.mine, "reference": args.reference}
    print(to_markdown(result.diff, result.suggestions, sources))
    if args.json:
        Path(args.json).write_text(
            to_json(result.mine, result.reference, result.diff, result.suggestions, sources),
            encoding="utf-8",
        )
        print(f"\nInforme JSON guardado en {args.json}")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from tonematch.web.server import serve

    try:
        serve(port=args.port, open_browser=not args.no_browser)
    except OSError as exc:
        print(
            f"Error: no se pudo abrir el puerto {args.port} ({exc}). Prueba con --port 8766.",
            file=sys.stderr,
        )
        return 2
    return 0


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
        required=True,
        nargs="+",
        help="guitarra aislada del original y/o covers (se promedian)",
    )
    c.add_argument("--start", type=float, help="inicio en tu grabación (s)")
    c.add_argument("--end", type=float, help="fin en tu grabación (s)")
    c.add_argument("--ref-start", type=float, help="inicio en las referencias (s)")
    c.add_argument("--ref-end", type=float, help="fin en las referencias (s)")
    c.add_argument("--json", help="ruta donde guardar el informe JSON")
    c.set_defaults(func=cmd_compare)

    s = sub.add_parser("serve", help="Abre la interfaz web local en el navegador.")
    s.add_argument("--port", type=int, default=8765, help="puerto local (por defecto 8765)")
    s.add_argument(
        "--no-browser", action="store_true", help="no abrir el navegador automáticamente"
    )
    s.set_defaults(func=cmd_serve)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (AudioLoadError, AnalysisError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
