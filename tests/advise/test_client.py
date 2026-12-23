"""The real SDK against a local server that imitates the API. Nothing leaves the computer."""

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from tests.advise.conftest import api_message, reply
from tonematch.advise import client
from tonematch.advise.request import REPLY_SCHEMA, AdviceError


@pytest.fixture
def api(monkeypatch):
    """Local API. Set `status` and `body`; the requests received are in `seen`."""

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            server.seen.append((self.path, dict(self.headers), json.loads(body)))
            time.sleep(server.delay)
            raw = server.body if isinstance(server.body, str) else json.dumps(server.body)
            out = raw.encode()
            self.send_response(server.status)
            self.send_header("Content-Type", server.content_type)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.seen, server.status, server.body = [], 200, api_message(reply())
    server.delay, server.content_type = 0, "application/json"
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv(client.KEY_VARIABLE, "clave-de-prueba")
    yield server
    server.shutdown()
    thread.join()
    server.server_close()


def test_request_and_reply(api, request_):
    answer = client.send(request_)
    assert answer.data == reply()
    assert (answer.input_tokens, answer.output_tokens) == (123, 50)
    (path, headers, body) = api.seen[0]
    headers = {k.lower(): v for k, v in headers.items()}
    assert path.startswith("/v1/messages")
    assert "clave-de-prueba" in headers["authorization"]
    assert client.FALLBACK_BETA in headers["anthropic-beta"]
    assert body["model"] == client.MODEL
    assert body["fallbacks"] == "default"
    assert body["messages"] == [{"role": "user", "content": request_.data}]
    assert body["system"][0]["text"] == request_.system
    assert body["output_config"]["format"]["schema"] == REPLY_SCHEMA
    assert "clave-de-prueba" not in json.dumps(body)


@pytest.mark.parametrize(
    ("status", "message"),
    [(401, "rechazó la clave"), (429, "límite de uso"), (400, "error \\(400\\)"), (529, "529")],
)
def test_api_errors_are_explained(api, request_, status, message):
    api.status = status
    api.body = {"type": "error", "error": {"type": "x", "message": "detalle"}}
    with pytest.raises(AdviceError, match=message):
        client.send(request_)


@pytest.mark.parametrize(
    ("stop", "message"),
    [
        ("refusal", "rechazó la petición"),
        ("max_tokens", "cortada"),
        ("schema_enforcement_failed", "formato"),
        ("pause_turn", "sin terminar"),
    ],
)
def test_unfinished_replies_are_not_used(api, request_, stop, message):
    api.body = api_message(reply(), stop)
    with pytest.raises(AdviceError, match=message):
        client.send(request_)


def test_reply_that_is_not_json(api, request_):
    api.body = api_message("hola")
    with pytest.raises(AdviceError, match="JSON válido"):
        client.send(request_)


def test_no_connection(monkeypatch, api, request_):
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://127.0.0.1:9")
    with pytest.raises(AdviceError, match="conectar"):
        client.send(request_)


def test_key_is_required_before_anything_is_sent(monkeypatch, api, request_):
    monkeypatch.setenv(client.KEY_VARIABLE, " ")
    with pytest.raises(AdviceError, match="ANTHROPIC_API_KEY.*\n?.*--dry-run"):
        client.send(request_)
    assert api.seen == []


def test_missing_package_says_how_to_install_it(monkeypatch, request_):
    monkeypatch.setenv(client.KEY_VARIABLE, "x")
    monkeypatch.setitem(sys.modules, "anthropic", None)
    with pytest.raises(AdviceError, match=r"\.\[llm\]"):
        client.send(request_)


@pytest.mark.parametrize(
    ("content_type", "body"),
    [
        ("text/html", "<html>proxy</html>"),
        ("application/json", '{"id": '),
        ("application/json", {}),
    ],
)
def test_reply_from_something_else(api, request_, content_type, body):
    api.content_type, api.body = content_type, body
    with pytest.raises(AdviceError, match="no puedo leer"):
        client.send(request_)


def test_slow_reply_is_requested_only_once(monkeypatch, api, request_):
    monkeypatch.setattr(client, "TIMEOUT_S", 0.2)
    api.delay = 0.5
    with pytest.raises(AdviceError, match="tardó demasiado"):
        client.send(request_)
    assert len(api.seen) == 1
