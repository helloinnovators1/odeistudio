"""Fail-closed, scope-bound registry for governed NEXUS tool execution."""
from __future__ import annotations

import hashlib
import json
import math
import re
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from odei_api.services.nexus_capabilities import NexusCapabilityDenied, NexusCapabilityPolicy
from odei_api.services.secret_redaction import redact_secrets

_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_MAX_ARGUMENT_BYTES = 16_384
_MAX_RESULT_CHARS = 16_000


class GovernedToolError(RuntimeError):
    """A tool is unknown, unauthorized, unapproved, or failed safely."""


class GovernedToolInputError(GovernedToolError):
    """Model-supplied tool arguments do not satisfy the registered schema."""


class GovernedToolExecutionUncertain(GovernedToolError):
    """A handler raised after dispatch; external side effects cannot be ruled out."""


class GovernedToolAuditError(GovernedToolError):
    """A durable tool audit event could not be written."""


@dataclass(frozen=True)
class ToolApproval:
    """Short-lived approval bound to one actor, resource, tool and argument digest."""

    organization_id: str
    project_id: str
    actor_issuer: str
    actor_subject: str
    tool_name: str
    arguments_sha256: str
    expires_at: float
    approval_id: str


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    capability: str
    schema: Mapping[str, Any]
    handler: Callable[[dict[str, Any]], Any]
    description: str = "Governed ODEI tool."
    approval_required: bool = True


def _validate_schema(schema: Mapping[str, Any]) -> None:
    """Accept only strict, fully validated primitive schemas for the dispatcher."""
    if not isinstance(schema, Mapping) or set(schema) != {
        "type", "properties", "required", "additionalProperties",
    }:
        raise ValueError("tool schema must be a strict object schema")
    properties = schema.get("properties")
    required = schema.get("required")
    if (
        schema.get("type") != "object"
        or not isinstance(properties, Mapping)
        or type(required) is not list
        or any(type(name) is not str for name in required)
        or len(required) != len(set(required))
        or set(required) != set(properties)
        or schema.get("additionalProperties") is not False
    ):
        raise ValueError("tool schema must be a strict object schema")

    # The dispatcher validates primitive values only. Reject nested schemas and
    # malformed constraints here rather than allowing runtime coercion or errors.
    allowed_types = {"string", "integer", "number", "boolean", "null"}
    allowed_keys = {"type", "minLength", "maxLength", "enum", "minimum", "maximum"}
    for name, specification in properties.items():
        if (
            type(name) is not str or not name
            or not isinstance(specification, Mapping)
            or type(specification.get("type")) is not str
            or specification.get("type") not in allowed_types
            or set(specification) - allowed_keys
        ):
            raise ValueError("tool property schema is unsupported")
        expected = specification["type"]
        for bound in ("minLength", "maxLength"):
            if bound in specification and (
                expected != "string" or type(specification[bound]) is bool
                or type(specification[bound]) is not int or specification[bound] < 0
            ):
                raise ValueError("tool string length constraint is invalid")
        if (
            "minLength" in specification and "maxLength" in specification
            and specification["minLength"] > specification["maxLength"]
        ):
            raise ValueError("tool string length constraints are inconsistent")
        for bound in ("minimum", "maximum"):
            if bound in specification and (
                expected not in {"integer", "number"}
                or type(specification[bound]) is bool
                or type(specification[bound]) not in (int, float)
                or (type(specification[bound]) is float and not math.isfinite(specification[bound]))
            ):
                raise ValueError("tool numeric constraint is invalid")
        if (
            "minimum" in specification and "maximum" in specification
            and specification["minimum"] > specification["maximum"]
        ):
            raise ValueError("tool numeric constraints are inconsistent")
        if "enum" in specification:
            values = specification["enum"]
            if type(values) is not list or not values or len(values) > 128:
                raise ValueError("tool enum constraint is invalid")
            for value in values:
                valid = (
                    (expected == "string" and type(value) is str)
                    or (expected == "integer" and type(value) is int)
                    or (
                        expected == "number" and type(value) in (int, float)
                        and (type(value) is not float or math.isfinite(value))
                    )
                    or (expected == "boolean" and type(value) is bool)
                    or (expected == "null" and value is None)
                )
                if not valid:
                    raise ValueError("tool enum value has an invalid type")


def _validate_arguments(schema: Mapping[str, Any], arguments: dict[str, Any]) -> None:
    """Validate the strict JSON-schema subset used by Responses function tools."""
    _validate_schema(schema)
    properties = schema.get("properties")
    required = schema.get("required")
    if set(arguments) - set(properties):
        raise GovernedToolInputError("tool arguments contain unsupported fields")
    if set(required) - set(arguments):
        raise GovernedToolInputError("tool arguments are missing required fields")

    for key, value in arguments.items():
        specification = properties.get(key)
        if not isinstance(specification, Mapping):
            raise GovernedToolError("tool argument schema is invalid")
        expected = specification.get("type")
        valid = (
            (expected == "string" and type(value) is str)
            or (expected == "integer" and type(value) is int)
            or (
                expected == "number" and type(value) in (int, float)
                and (type(value) is not float or math.isfinite(value))
            )
            or (expected == "boolean" and type(value) is bool)
            or (expected == "null" and value is None)
        )
        if not valid:
            raise GovernedToolInputError("tool argument has an invalid type")
        if expected == "string":
            if len(value) < specification.get("minLength", 0):
                raise GovernedToolInputError("tool argument is shorter than allowed")
            if len(value) > specification.get("maxLength", _MAX_ARGUMENT_BYTES):
                raise GovernedToolInputError("tool argument is longer than allowed")
        if "enum" in specification and value not in specification["enum"]:
            raise GovernedToolInputError("tool argument is not an allowed value")
        if expected in {"integer", "number"}:
            if "minimum" in specification and value < specification["minimum"]:
                raise GovernedToolInputError("tool argument is below the allowed minimum")
            if "maximum" in specification and value > specification["maximum"]:
                raise GovernedToolInputError("tool argument exceeds the allowed maximum")
        if expected == "array":
            if len(value) < specification.get("minItems", 0):
                raise GovernedToolInputError("tool argument contains too few items")
            if len(value) > specification.get("maxItems", _MAX_ARGUMENT_BYTES):
                raise GovernedToolInputError("tool argument contains too many items")


class GovernedToolRegistry:
    """Allow-listed tool dispatcher; model arguments never select scope or authority.

    Approval issuance is owned by the trusted API/UI. This registry only consumes
    opaque approval records supplied by that trusted layer and makes each one-use.
    Audit delivery is fail-closed before and after every side-effecting handler.
    """

    def __init__(
        self,
        *,
        mode: str,
        organization_id: str,
        project_id: str,
        actor_issuer: str,
        actor_subject: str,
        approval_consumer: Callable[[ToolApproval], bool] | None = None,
        approval_resolver: Callable[[str, dict[str, Any]], ToolApproval | None] | None = None,
        audit_sink: Callable[[dict[str, Any]], None],
    ) -> None:
        if mode not in {"ask", "plan", "agent", "debug"}:
            raise ValueError("mode is invalid")
        for value in (organization_id, project_id, actor_subject):
            if not isinstance(value, str) or not value.strip() or len(value) > 512:
                raise ValueError("tool execution scope is invalid")
        if not isinstance(actor_issuer, str) or not actor_issuer.startswith("https://"):
            raise ValueError("actor issuer must be HTTPS")
        if not callable(audit_sink):
            raise TypeError("a durable audit sink is required")
        self._mode = mode
        self._organization_id = organization_id
        self._project_id = project_id
        self._actor_issuer = actor_issuer
        self._actor_subject = actor_subject
        self._approval_consumer = approval_consumer
        self._approval_resolver = approval_resolver
        self._audit = audit_sink
        self._tools: dict[str, ToolDefinition] = {}
        self._consumed: set[str] = set()
        self._lock = threading.Lock()

    def register(self, definition: ToolDefinition) -> None:
        if not isinstance(definition, ToolDefinition) or not _NAME.fullmatch(definition.name):
            raise ValueError("tool definition is invalid")
        if definition.name in self._tools or not callable(definition.handler):
            raise ValueError("tool name is duplicated or handler is invalid")
        if not isinstance(definition.schema, Mapping):
            raise TypeError("tool schema must be an object")
        _validate_schema(definition.schema)
        if not isinstance(definition.description, str) or not definition.description.strip() or len(definition.description) > 1_000:
            raise ValueError("tool description is invalid")
        if not isinstance(definition.approval_required, bool):
            raise TypeError("tool approval_required must be a boolean")
        # Only explicitly enumerated read-only capabilities may opt out of
        # one-use approval. Unknown/future capabilities default to approval,
        # preventing a newly introduced write capability from being registered
        # with approval_required=False by mistake.
        approval_exempt_capabilities = {
            "chat.read", "chat.debug", "task.plan", "workspace.inspect",
            "workspace.read", "patch.propose", "mcp.read", "web.search", "web.fetch",
            "skills.read",
        }
        if (
            definition.capability not in approval_exempt_capabilities
            and not definition.approval_required
        ):
            raise GovernedToolError(
                "approval is mandatory for capabilities that are not explicitly read-only"
            )
        try:
            NexusCapabilityPolicy.require(self._mode, definition.capability)
        except NexusCapabilityDenied as exc:
            raise GovernedToolError("tool capability is not granted in this mode") from exc
        self._tools[definition.name] = definition

    def schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "name": item.name,
                "description": item.description,
                "strict": True,
                "parameters": dict(item.schema),
            }
            for item in self._tools.values()
        ]

    @staticmethod
    def _digest(tool_name: str, arguments: dict[str, Any]) -> str:
        if type(tool_name) is not str or type(arguments) is not dict:
            raise GovernedToolError("tool arguments are not canonical JSON")
        try:
            encoded = json.dumps(
                {"tool_name": tool_name, "arguments": arguments},
                sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeEncodeError) as exc:
            raise GovernedToolError("tool arguments are not canonical JSON") from exc
        if len(encoded) > _MAX_ARGUMENT_BYTES:
            raise GovernedToolError("tool arguments exceed the size limit")
        return hashlib.sha256(encoded).hexdigest()

    def execute(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        approval: ToolApproval | None = None,
    ) -> str:
        definition = self._tools.get(name)
        if definition is None:
            raise GovernedToolError("tool is not registered")
        if type(arguments) is not dict:
            raise GovernedToolError("tool arguments must be a JSON object")
        _validate_arguments(definition.schema, arguments)
        digest = self._digest(name, arguments)
        if definition.approval_required:
            if approval is None and self._approval_resolver is not None:
                approval = self._approval_resolver(name, dict(arguments))
            if approval is None or self._approval_consumer is None:
                raise GovernedToolError("explicit user approval is required")
            if type(approval) is not ToolApproval:
                raise GovernedToolError("approval record is invalid")
            approval_strings = (
                approval.organization_id, approval.project_id, approval.actor_issuer,
                approval.actor_subject, approval.tool_name, approval.arguments_sha256,
                approval.approval_id,
            )
            if (
                any(type(value) is not str or not value for value in approval_strings)
                or re.fullmatch(r"[0-9a-f]{64}", approval.arguments_sha256) is None
                or type(approval.expires_at) not in (int, float)
                or not math.isfinite(approval.expires_at)
            ):
                raise GovernedToolError("approval record is invalid")
            expected = (
                self._organization_id, self._project_id, self._actor_issuer,
                self._actor_subject, name, digest,
            )
            actual = (
                approval.organization_id, approval.project_id, approval.actor_issuer,
                approval.actor_subject, approval.tool_name, approval.arguments_sha256,
            )
            if actual != expected or approval.expires_at <= time.time():
                raise GovernedToolError("approval does not match this action or has expired")
            with self._lock:
                if approval.approval_id in self._consumed:
                    raise GovernedToolError("approval has already been consumed")
                self._consumed.add(approval.approval_id)
            if self._approval_consumer(approval) is not True:
                raise GovernedToolError("approval could not be verified or consumed")

        event = {
            "organization_id": self._organization_id,
            "project_id": self._project_id,
            "actor_issuer": self._actor_issuer,
            "actor_subject": self._actor_subject,
            "tool_name": name,
            "arguments_sha256": digest,
            "approval_id": approval.approval_id if approval else None,
        }
        try:
            self._audit({"event": "nexus.tool.started", **event})
        except Exception as exc:
            raise GovernedToolAuditError("audit unavailable; tool execution stopped") from exc
        try:
            result = definition.handler(dict(arguments))
            rendered = result if isinstance(result, str) else json.dumps(
                result, ensure_ascii=False, default=str
            )
            rendered = redact_secrets(rendered[:_MAX_RESULT_CHARS])
        except (ValueError, OSError) as exc:
            # Preserve bounded argument/workspace validation errors for the agent loop.
            try:
                self._audit({"event": "nexus.tool.failed", **event, "error_type": type(exc).__name__})
            except Exception as audit_exc:
                raise GovernedToolAuditError("audit unavailable; tool failure could not be recorded") from audit_exc
            raise GovernedToolExecutionUncertain(
                "tool handler failed after dispatch; external side effects are uncertain"
            ) from exc
        except Exception as exc:
            try:
                self._audit({"event": "nexus.tool.failed", **event, "error_type": type(exc).__name__})
            except Exception as audit_exc:
                raise GovernedToolAuditError("audit unavailable; tool failure could not be recorded") from audit_exc
            raise GovernedToolExecutionUncertain(
                "tool handler failed after dispatch; external side effects are uncertain"
            ) from exc
        try:
            self._audit({"event": "nexus.tool.completed", **event})
        except Exception as exc:
            raise GovernedToolAuditError(
                "tool result is uncertain because audit delivery failed"
            ) from exc
        return rendered
