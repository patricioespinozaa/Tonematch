"""Servidor web local de tonematch (F0007).

Solo biblioteca estándar: sirve la interfaz estática y expone `POST /api/compare`.
Escucha únicamente en 127.0.0.1: es una herramienta personal, no un servicio público.
"""

from __future__ import annotations

import json
import mimetypes
import re
import shutil
import tempfile
from email.parser import BytesParser
from email.policy import HTTP
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path

from tonematch import __version__
from tonematch.analysis.features import AnalysisError
from tonematch.audio.io import AudioLoadError
from tonematch.report import to_dict
from tonematch.service import Segment, run_comparison

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
MAX_UPLOAD_BYTES = 200 * 1024 * 1024  # 200 MB en total por comparación
ALLOWED_SUFFIXES = {".wav", ".flac", ".ogg", ".mp3"}
STATIC_FILES = {"/": "index.html", "/app.js": "app.js", "/app.css": "app.css"}


class BadRequest(Exception):
    """Error del usuario: se devuelve como 400 con `detail`."""


def _static(name: str) -> bytes:
    return resources.files("tonematch.web").joinpath("static", name).read_bytes()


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
    if number < 0:
        raise BadRequest(f"'{field}' no puede ser negativo.")
    return number


def _segment(fields: dict[str, str], start_key: str, end_key: str) -> Segment:
    start = _float_or_none(fields.get(start_key), start_key)
    end = _float_or_none(fields.get(end_key), end_key)
    if start is not None and end is not None and end <= start:
        raise BadRequest("El fin del fragmento debe ser mayor que el inicio.")
    return Segment(start, end)


def parse_multipart(
    content_type: str, body: bytes
) -> tuple[dict[str, str], list[tuple[str, str, bytes]]]:
    """Devuelve (campos de texto, [(campo, nombre_archivo, datos)])."""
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


def compare_upload(content_type: str, body: bytes) -> dict:
    fields, files = parse_multipart(content_type, body)
    mine_files = [f for f in files if f[0] == "mine" and f[2]]
    ref_files = [f for f in files if f[0] == "reference" and f[2]]
    if not mine_files:
        raise BadRequest("Falta tu grabación.")
    if not ref_files:
        raise BadRequest("Falta al menos una referencia.")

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

        result = run_comparison(
            mine_path,
            ref_paths,
            mine_segment=_segment(fields, "start", "end"),
            reference_segment=_segment(fields, "ref_start", "ref_end"),
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    return to_dict(
        result.mine,
        result.reference,
        result.diff,
        result.suggestions,
        {"mine": mine_name, "reference": ref_names},
    )


class Handler(BaseHTTPRequestHandler):
    server_version = f"tonematch/{__version__}"

    def log_message(self, fmt: str, *args) -> None:  # silencioso salvo errores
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
        self._send(
            status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8"
        )

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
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
        if self.path.split("?", 1)[0] != "/api/compare":
            return self._json(HTTPStatus.NOT_FOUND, {"detail": "No encontrado."})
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
        try:
            report = compare_upload(self.headers.get("Content-Type", ""), body)
        except (BadRequest, AudioLoadError, AnalysisError) as exc:
            # Quitar el prefijo interno de los archivos temporales del mensaje.
            detail = re.sub(r"\b(mine|ref\d+)__", "", str(exc))
            return self._json(HTTPStatus.BAD_REQUEST, {"detail": detail})
        except Exception as exc:  # noqa: BLE001  # pragma: no cover - último recurso
            self.log_error("Error inesperado: %r", exc)
            return self._json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"detail": "Error inesperado al analizar. Revisa la consola."},
            )
        self._json(HTTPStatus.OK, report)


def make_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), Handler)


def serve(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, open_browser: bool = True) -> None:
    server = make_server(host, port)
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
