"""The only module that uses the network (F0004): sends a request to the Claude API.

The `anthropic` package is optional and is imported on use, so the rest of tonematch works
without it. The key is read only from the environment.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

from tonematch.advise.request import REPLY_SCHEMA, AdviceError, AdviceRequest

MODEL = "claude-opus-5-6"
EFFORT = "medium"
MAX_TOKENS = 16_000  # includes the model's thinking
TIMEOUT_S = 600.0  # a long reply takes minutes
CONNECT_S = 10.0
KEY_VARIABLE = "ANTHROPIC_API_KEY"
# If the model declines a request by mistake, the API retries it with another Claude model.
FALLBACK_BETA = "server-side-fallback-2026-07-01"

_STOPPED = {
    "refusal": "El modelo rechazó la petición.",
    "max_tokens": "La respuesta quedó cortada. Vuelve a intentarlo.",
    "schema_enforcement_failed": "La respuesta no tuvo el formato pedido. Vuelve a intentarlo.",
}


@dataclass(frozen=True)
class Reply:
    data: Any  # JSON of the reply, not checked yet
    model: str  # model that answered
    input_tokens: int  # cached ones included
    output_tokens: int


def _load_sdk() -> Any:
    try:
        import anthropic
    except ImportError as exc:
        raise AdviceError(
            'Falta el paquete anthropic. Instálalo con: pip install -e ".[llm]"'
        ) from exc
    return anthropic


def send(request: AdviceRequest) -> Reply:
    """Ask Claude for advice. Raises `AdviceError` if there is no usable reply."""
    key = os.environ.get(KEY_VARIABLE, "").strip()
    if not key:
        raise AdviceError(
            f"Falta tu clave de la API de Claude en la variable de entorno {KEY_VARIABLE}. "
            "Para ver qué se enviaría sin usarla, agrega --dry-run."
        )
    sdk = _load_sdk()
    unreadable = "La API respondió algo que no puedo leer. Revisa tu conexión o proxy."
    try:
        # Without retries: a request that times out may be charged, and so would its copies.
        with sdk.Anthropic(
            api_key=key, timeout=sdk.Timeout(TIMEOUT_S, connect=CONNECT_S), max_retries=0
        ) as client:
            message = client.beta.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                betas=[FALLBACK_BETA],
                fallbacks="default",
                system=[
                    {
                        "type": "text",
                        "text": request.system,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=[{"role": "user", "content": request.data}],
                output_config={
                    "effort": EFFORT,
                    "format": {"type": "json_schema", "schema": REPLY_SCHEMA},
                },
            )
    except (sdk.AuthenticationError, sdk.PermissionDeniedError) as exc:
        raise AdviceError(f"La API rechazó la clave de {KEY_VARIABLE}. Revísala.") from exc
    except sdk.RateLimitError as exc:
        raise AdviceError("Llegaste al límite de uso de la API. Prueba más tarde.") from exc
    except sdk.APIStatusError as exc:
        raise AdviceError(f"La API respondió con un error ({exc.status_code}): {exc}") from exc
    except sdk.APITimeoutError as exc:
        raise AdviceError("La API tardó demasiado en responder. Vuelve a intentarlo.") from exc
    except sdk.APIConnectionError as exc:
        raise AdviceError("No se pudo conectar con la API. Revisa tu conexión.") from exc
    except (sdk.APIError, json.JSONDecodeError) as exc:
        raise AdviceError(unreadable) from exc
    # The SDK returns the bare text of a response that is not JSON.
    if not isinstance(message, sdk.types.beta.BetaMessage) or not message.usage:
        raise AdviceError(unreadable)

    if message.stop_reason != "end_turn":
        reason = _STOPPED.get(message.stop_reason, f"Respuesta sin terminar: {message.stop_reason}")
        raise AdviceError(reason)
    text = next((b.text for b in reversed(message.content) if b.type == "text"), "")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AdviceError("La respuesta no es un JSON válido. Vuelve a intentarlo.") from exc
    usage = message.usage
    read = usage.input_tokens + (usage.cache_creation_input_tokens or 0)
    read += usage.cache_read_input_tokens or 0
    return Reply(data, message.model, read, usage.output_tokens)
