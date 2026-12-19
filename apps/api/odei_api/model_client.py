"""Server-side NEXUS model catalog and OpenAI-compatible provider routing.

Only public model metadata is returned to browsers. Provider credentials are
resolved from server environment variables and are never serialized.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from openai import OpenAI

from odei_api.config import get_settings


class ModelConfigurationError(RuntimeError):
    """Raised when no configured NEXUS model can serve a request."""


@dataclass(frozen=True)
class ModelRoute:
    id: str
    label: str
    provider: str
    model: str
    api_key: str
    base_url: str | None
    is_default: bool
    supports_images: bool


_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
_ENV_NAME = re.compile(r"^[A-Z][A-Z0-9_]{0,127}$")
_ALLOWED_KEYS = {"id", "label", "provider", "model", "api_key_env", "base_url", "default", "supports_images"}


def _secret_for(env_name: str) -> str:
    settings = get_settings()
    if env_name == "OPENAI_API_KEY" and settings.openai_api_key is not None:
        return settings.openai_api_key.get_secret_value()
    return os.environ.get(env_name, "").strip()


def _validate_base_url(value: object) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 2_048:
        raise ModelConfigurationError("A valid HTTPS base_url is required for compatible providers")
    try:
        parsed = urlsplit(value.strip())
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ModelConfigurationError("A provider base_url is invalid") from exc
    loopback = hostname in {"localhost", "127.0.0.1", "::1"}
    if (
        parsed.scheme not in ({"https", "http"} if loopback else {"https"})
        or not parsed.netloc or not hostname
        or parsed.username or parsed.password or parsed.query or parsed.fragment
        or (port is not None and not 1 <= port <= 65_535)
    ):
        raise ModelConfigurationError("Provider base_url must be HTTPS (HTTP only on loopback)")
    return value.strip().rstrip("/")


def _configured_routes() -> list[ModelRoute]:
    settings = get_settings()
    raw = settings.nexus_models_json.strip()
    definitions: list[dict] = []
    if raw:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ModelConfigurationError("NEXUS model catalog JSON is invalid") from exc
        if not isinstance(parsed, list) or not 1 <= len(parsed) <= 32:
            raise ModelConfigurationError("NEXUS model catalog must contain 1 to 32 entries")
        definitions = parsed
    else:
        if settings.openai_api_key is None or not settings.openai_api_key.get_secret_value():
            return []
        if not settings.openai_model or not settings.openai_model.strip():
            return []
        definitions = [{
            "id": "default",
            "label": settings.openai_model.strip(),
            "provider": "openai",
            "model": settings.openai_model.strip(),
            "api_key_env": "OPENAI_API_KEY",
            "default": True,
        }]

    routes: list[ModelRoute] = []
    seen: set[str] = set()
    defaults = 0
    for item in definitions:
        if not isinstance(item, dict) or set(item) - _ALLOWED_KEYS:
            raise ModelConfigurationError("A NEXUS model catalog entry contains unsupported fields")
        model_id, label, provider, model_name = (
            item.get("id"), item.get("label"), item.get("provider"), item.get("model")
        )
        if (
            not isinstance(model_id, str) or not _ID.fullmatch(model_id)
            or model_id in seen
            or not isinstance(label, str) or not label.strip() or len(label) > 80
            or not isinstance(provider, str)
            or provider not in {"openai", "openai-responses-compatible"}
            or not isinstance(model_name, str) or not model_name.strip() or len(model_name) > 128
        ):
            raise ModelConfigurationError("A NEXUS model catalog entry is invalid")
        seen.add(model_id)
        key_env = item.get("api_key_env", "OPENAI_API_KEY")
        if not isinstance(key_env, str) or not _ENV_NAME.fullmatch(key_env):
            raise ModelConfigurationError("A NEXUS model api_key_env is invalid")
        base_url = item.get("base_url")
        if provider == "openai-responses-compatible":
            base_url = _validate_base_url(base_url)
        elif base_url is not None:
            raise ModelConfigurationError("The openai provider does not accept a custom base_url")
        is_default = item.get("default", False)
        supports_images = item.get("supports_images", False)
        if not isinstance(is_default, bool) or not isinstance(supports_images, bool):
            raise ModelConfigurationError("NEXUS model default and supports_images flags must be boolean")
        defaults += int(is_default)
        if defaults > 1:
            raise ModelConfigurationError("Only one NEXUS model may be marked as the default")
        api_key = _secret_for(key_env)
        if api_key:
            routes.append(ModelRoute(
                id=model_id, label=label.strip(), provider=provider,
                model=model_name.strip(), api_key=api_key,
                base_url=base_url, is_default=is_default,
                supports_images=supports_images,
            ))
    return routes


def list_available_models() -> list[dict[str, str | bool]]:
    """Return safe model metadata for an authenticated model picker."""
    routes = _configured_routes()
    if routes and not any(item.is_default for item in routes) and len(routes) == 1:
        routes[0] = ModelRoute(**{**routes[0].__dict__, "is_default": True})
    return [{
        "id": item.id,
        "label": item.label,
        "provider": item.provider,
        "model": item.model,
        "is_default": item.is_default,
        "supports_images": item.supports_images,
    } for item in routes]


def get_openai_client(model_id: str | None = None) -> tuple[OpenAI, str]:
    """Resolve a configured model route without accepting provider URLs or keys from clients."""
    routes = _configured_routes()
    if not routes:
        raise ModelConfigurationError("No NEXUS model provider is configured")
    if model_id is not None:
        if not isinstance(model_id, str) or not _ID.fullmatch(model_id):
            raise ModelConfigurationError("The requested NEXUS model is invalid")
        selected = next((item for item in routes if item.id == model_id), None)
        if selected is None:
            raise ModelConfigurationError("The requested NEXUS model is not available")
    else:
        selected = next((item for item in routes if item.is_default), None)
        if selected is None and len(routes) == 1:
            selected = routes[0]
        if selected is None:
            raise ModelConfigurationError("Select a NEXUS model before sending a request")
    client = OpenAI(
        api_key=selected.api_key,
        **({"base_url": selected.base_url} if selected.base_url else {}),
    )
    return client, selected.model


def model_supports_images(model_id: str | None = None) -> bool:
    """Return the explicitly configured image capability for the selected route."""
    routes = _configured_routes()
    if not routes:
        raise ModelConfigurationError("No NEXUS model provider is configured")
    if model_id is not None:
        if not isinstance(model_id, str) or not _ID.fullmatch(model_id):
            raise ModelConfigurationError("The requested NEXUS model is invalid")
        selected = next((item for item in routes if item.id == model_id), None)
        if selected is None:
            raise ModelConfigurationError("The requested NEXUS model is not available")
    else:
        selected = next((item for item in routes if item.is_default), None)
        if selected is None and len(routes) == 1:
            selected = routes[0]
        if selected is None:
            raise ModelConfigurationError("Select a NEXUS model before sending a request")
    return selected.supports_images
