"""Local web server for tonematch (F0007).

Standard library only: serves the static interface and exposes `POST /api/compare`, and
`GET /api/songs` and `POST /api/songs/apply` for the song sheets (F0013). It listens only on 127.0.0.1: it is a personal tool, not a public service.
"""

from __future__ import annotations

import json
import math
import mimetypes
import re
import shutil
import tempfile
import threading
from collections.abc import Callable
from email.parser import BytesParser
from email.policy import HTTP
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path

from tonematch import __version__
from tonematch.analysis.features import AnalysisError
from tonematch.audio.io import AudioLoadError
from tonematch.catalog.patch import PatchError
from tonematch.recommend.calibration import Calibration
from tonematch.recommend.eq_model import CONTROLS
from tonematch.report import to_dict
from tonematch.service import LearnInput, Segment, run_comparison
from tonematch.web.songs import SONG_ERRORS, apply_payload, songs_payload, start_from

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
MAX_UPLOAD_BYTES = 200 * 1024 * 1024  # 200 MB in total per comparison
ALLOWED_SUFFIXES = {".wav", ".flac", ".ogg", ".mp3"}
# URL → file in `static/`. A new view module must be added here.
STATIC_FILES = {
    "/": "index.html",
    "/app.css": "app.css",
    "/app.js": "app.js",
    "/examples/riff-de-ejemplo.json": "examples/riff-de-ejemplo.json",
    "/js/dom.js": "js/dom.js",
    "/js/format.js": "js/format.js",
    "/js/history.js": "js/history.js",
    "/js/iterations.js": "js/iterations.js",
    "/js/listen.js": "js/listen.js",
    "/js/player.js": "js/player.js",
    "/js/range.js": "js/range.js",
    "/js/practice/file.js": "js/practice/file.js",
    "/js/practice/player.js": "js/practice/player.js",
    "/js/practice/preferences.js": "js/practice/preferences.js",
    "/js/practice/schema.js": "js/practice/schema.js",
    "/js/practice/sheet.js": "js/practice/sheet.js",
    "/js/practice/song.js": "js/practice/song.js",
    "/js/practice/view.js": "js/practice/view.js",
    "/js/report.js": "js/report.js",
    "/js/songs.js": "js/songs.js",
    "/js/state.js": "js/state.js",
    "/js/upload.js": "js/upload.js",
}


class BadRequest(Exception):
    """User error: returned as a 400 with `detail`."""


def _static(name: str) -> bytes:
    return resources.files("tonematch.web").joinpath("static", *name.split("/")).read_bytes()


def _safe_name(filename: str | None, fallback: str) -> str:
    name = Path(filename or fallback).name
    name = re.sub(r"[^\w.\- ]", "_", name).strip() or fallback
    if Path(name).suffix.lower() not in ALLOWED_SUFFIXES:
        raise BadRequest(f"{name}: formato no admitido. Usa WAV, FLAC, OGG o MP3.")
    return name


def _float_or_none(value: str | None, field: str) -> float | None:
    if value is None or value.strip() == "":
        return None
    try:
        number = float(value.replace(",", "."))
    except ValueError:
        raise BadRequest(f"'{field}' debe ser un número de segundos.") from None
    if not math.isfinite(number):
        raise BadRequest(f"'{field}' debe ser un número de segundos.")
    if number < 0:
        raise BadRequest(f"'{field}' no puede ser negativo.")
    return number


def _segment(fields: dict[str, str], start_key: str, end_key: str) -> Segment:
    start = _float_or_none(fields.get(start_key), start_key)
    end = _float_or_none(fields.get(end_key), end_key)
    return _ordered(start, end)


def _ordered(start: float | None, end: float | None) -> Segment:
    if start is not None and end is not None and end <= start:
        raise BadRequest("El fin del fragmento debe ser mayor que el inicio.")
    return Segment(start, end)


def parse_ref_segments(raw: str | None, names: list[str]) -> list[Segment] | None:
    """One range per reference, sent by the Subir view as `[[start, end], …]` in seconds.

    `null` means the start or the end of the file. Returns None if the field was not sent.
    """
    if not raw:
        return None

    def seconds(value: object) -> float | None:
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError
        number = float(value)
        if not math.isfinite(number) or number < 0:
            raise ValueError
        return number

    try:
        data = json.loads(raw)
        if not isinstance(data, list) or len(data) != len(names):
            raise ValueError
        pairs = [(seconds(start), seconds(end)) for start, end in data]
    except (ValueError, TypeError, OverflowError, RecursionError):
        raise BadRequest("Los tramos de las referencias no son válidos.") from None
    segments = []
    for name, (start, end) in zip(names, pairs, strict=True):
        try:
            segments.append(_ordered(start, end))
        except BadRequest as exc:  # say which reference failed
            raise BadRequest(f"{name}: {exc}") from None
    return segments


def parse_multipart(
    content_type: str, body: bytes
) -> tuple[dict[str, str], list[tuple[str, str, bytes]]]:
    """Return (text fields, [(field, file_name, data)])."""
    if not content_type.startswith("multipart/form-data"):
        raise BadRequest("Se esperaba multipart/form-data.")
    message = BytesParser(policy=HTTP).parsebytes(
        b"Content-Type: " + content_type.encode() + b"\r\n\r\n" + body
    )
    if not message.is_multipart():
        raise BadRequest("Formulario vacío o mal formado.")
    fields: dict[str, str] = {}
    files: list[tuple[str, str, bytes]] = []
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        filename = part.get_filename()
        payload = part.get_payload(decode=True) or b""
        if filename is not None:
            files.append((name, filename, payload))
        else:
            fields[name] = payload.decode("utf-8", errors="replace")
    return fields, files


def parse_learn(raw: str | None, n_bands: int = 20) -> LearnInput | None:
    """Previous take and moved knobs, sent by the Iteraciones view (optional)."""
    if not raw:
        return None
    try:
        data = json.loads(raw)
        curve = [float(v) for v in data["previous_mine_curve"]]
        applied = {str(a["control_id"]): float(a["points"]) for a in data.get("applied", [])}
        other = bool(data.get("other_changes", False))
    except (ValueError, KeyError, TypeError):
        raise BadRequest("Datos de aprendizaje inválidos.") from None
    if len(curve) != n_bands or not all(abs(v) < 200 for v in curve):
        raise BadRequest("Datos de aprendizaje inválidos.")
    applied = {c: p for c, p in applied.items() if c in CONTROLS and abs(p) <= 100}
    return LearnInput(curve, applied, other)


_calibration_lock = threading.Lock()
_songs_lock = threading.Lock()


def compare_upload(
    content_type: str,
    body: bytes,
    calibration_path: Path | None = None,
    profile: str = "default",
    songs_folder: Path | None = None,
) -> dict:
    fields, files = parse_multipart(content_type, body)
    learn = parse_learn(fields.get("learn"))
    mine_files = [f for f in files if f[0] == "mine" and f[2]]
    all_refs = [f for f in files if f[0] == "reference"]
    # There is one range for each file sent, also for the empty ones, which are ignored.
    ref_segments = parse_ref_segments(fields.get("ref_segments"), [f[1] for f in all_refs])
    if ref_segments is not None:
        ref_segments = [s for s, f in zip(ref_segments, all_refs, strict=True) if f[2]]
    ref_files = [f for f in all_refs if f[2]]
    if not mine_files:
        raise BadRequest("Falta tu grabación.")
    if not ref_files:
        raise BadRequest("Falta al menos una referencia.")
    song = start_from(fields, songs_folder)

    tmp = Path(tempfile.mkdtemp(prefix="tonematch-"))
    try:
        mine_name = _safe_name(mine_files[0][1], "mia.wav")
        mine_path = tmp / f"mine__{mine_name}"
        mine_path.write_bytes(mine_files[0][2])

        ref_names, ref_paths = [], []
        for i, (_, filename, data) in enumerate(ref_files):
            name = _safe_name(filename, f"referencia_{i + 1}.wav")
            path = tmp / f"ref{i}__{name}"
            path.write_bytes(data)
            ref_names.append(name)
            ref_paths.append(path)

        with _calibration_lock:
            calibration = Calibration.load(calibration_path, profile=profile)
            result = run_comparison(
                mine_path,
                ref_paths,
                mine_segment=_segment(fields, "start", "end"),
                reference_segment=_segment(fields, "ref_start", "ref_end"),
                reference_segments=ref_segments,
                calibration=calibration,
                learn=learn,
                patch=None if song else fields.get("patch"),
                song=song,
            )
            if result.learned:
                calibration.save(calibration_path)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    return to_dict(result, {"mine": mine_name, "reference": ref_names})


class Handler(BaseHTTPRequestHandler):
    server_version = f"tonematch/{__version__}"

    def log_message(self, fmt: str, *args) -> None:  # silent except for errors
        if args and str(args[1]).startswith(("4", "5")):
            super().log_message(fmt, *args)

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, data: dict) -> None:
        body = json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
        self._send(status, body, "application/json; charset=utf-8")

    def _is_local(self) -> bool:
        """Tell whether the request comes from this interface and not from another website.

        Another page open in the browser can send requests to 127.0.0.1. The sheets are the
        user's files, so the endpoints that read them check the host and the origin.
        """
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        known = host.rsplit(":", 1)[0] in ("127.0.0.1", "localhost")
        return known and origin in (None, f"http://{host}")

    def _forbidden(self) -> None:
        self._json(HTTPStatus.FORBIDDEN, {"detail": "Pedido no permitido."})

    def _songs(self, answer: Callable[[], dict]) -> None:
        """Answer a request about the song sheets."""
        if not self._is_local():
            return self._forbidden()
        try:
            with _songs_lock:
                data = answer()
        except SONG_ERRORS as exc:
            return self._json(HTTPStatus.BAD_REQUEST, {"detail": str(exc)})
        except Exception as exc:  # noqa: BLE001  # pragma: no cover - last resort
            self.log_error("Error inesperado: %r", exc)
            detail = "Error inesperado con las fichas. Revisa la consola."
            return self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"detail": detail})
        self._json(HTTPStatus.OK, data)

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/api/songs":
            return self._songs(lambda: songs_payload(self.server.songs_folder))
        if path == "/api/health":
            return self._json(HTTPStatus.OK, {"status": "ok", "version": __version__})
        name = STATIC_FILES.get(path)
        if name is None:
            return self._json(HTTPStatus.NOT_FOUND, {"detail": "No encontrado."})
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        self._send(HTTPStatus.OK, _static(name), ctype)

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        if path not in ("/api/compare", "/api/songs/apply"):
            return self._json(HTTPStatus.NOT_FOUND, {"detail": "No encontrado."})
        if not self._is_local():  # before reading the body, which can be large
            return self._forbidden()
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            return self._json(HTTPStatus.BAD_REQUEST, {"detail": "No se recibieron archivos."})
        if length > MAX_UPLOAD_BYTES:
            return self._json(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                {"detail": "Los archivos superan 200 MB en total. Recorta el fragmento."},
            )
        body = self.rfile.read(length)
        if path == "/api/songs/apply":
            return self._songs(lambda: apply_payload(body, self.server.songs_folder))
        try:
            report = compare_upload(
                self.headers.get("Content-Type", ""),
                body,
                getattr(self.server, "calibration_path", None),
                getattr(self.server, "profile", "default"),
                self.server.songs_folder,
            )
        except (BadRequest, AudioLoadError, AnalysisError, PatchError, *SONG_ERRORS) as exc:
            # Remove the internal prefix of the temporary files from the message.
            detail = re.sub(r"\b(mine|ref\d+)__", "", str(exc))
            return self._json(HTTPStatus.BAD_REQUEST, {"detail": detail})
        except Exception as exc:  # noqa: BLE001  # pragma: no cover - last resort
            self.log_error("Error inesperado: %r", exc)
            return self._json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"detail": "Error inesperado al analizar. Revisa la consola."},
            )
        self._json(HTTPStatus.OK, report)


def make_server(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    calibration_path: Path | None = None,
    profile: str = "default",
    songs_folder: Path | None = None,
) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), Handler)
    server.calibration_path = calibration_path  # None = ~/.tonematch/calibration.json
    server.profile = profile
    server.songs_folder = songs_folder  # None = TONEMATCH_SONGS_DIR or ~/.tonematch/songs
    return server


def serve(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    open_browser: bool = True,
    calibration_path: Path | None = None,
    profile: str = "default",
) -> None:
    server = make_server(host, port, calibration_path, profile)
    url = f"http://{host}:{server.server_address[1]}/"
    print(f"tonematch está en {url}  (Ctrl+C para salir)")
    if open_browser:
        import webbrowser

        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        server.server_close()
