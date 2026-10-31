"""Línea de comandos: `tonematch analyze` y `tonematch compare`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from tonematch.analysis.compare import average_profiles, compare
from tonematch.analysis.features import AnalysisError, analyze
from tonematch.audio.io import AudioLoadError, load_audio
from tonematch.recommend.rules import suggest
from tonematch.report import to_json, to_markdown


def _profile(path: str, start: float | None, end: float | None):
    audio = load_audio(path, start_s=start, end_s=end)
    return analyze(audio.samples, audio.sample_rate)


def cmd_analyze(args: argparse.Namespace) -> int:
    profile = _profile(args.file, args.start, args.end)
    print(json.dumps(profile.to_dict(), indent=2, ensure_ascii=False))
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    mine = _profile(args.mine, args.start, args.end)
    refs = [_profile(r, args.ref_start, args.ref_end) for r in args.reference]
    reference = average_profiles(refs)
    diff = compare(mine, reference)
    suggestions = suggest(diff)
    sources = {"mine": args.mine, "reference": args.reference}

    print(to_markdown(diff, suggestions, sources))
    if args.json:
        Path(args.json).write_text(
            to_json(mine, reference, diff, suggestions, sources), encoding="utf-8"
        )
        print(f"\nInforme JSON guardado en {args.json}")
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
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (AudioLoadError, AnalysisError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
