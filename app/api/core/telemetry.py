"""Instrumentation OpenTelemetry optionnelle (traces et métriques OTLP/HTTP).

Désactivée sans surcoût lorsque `OTEL_EXPORTER_OTLP_ENDPOINT` est vide ou absent.
"""

from __future__ import annotations

import os
import secrets
import time
from collections.abc import Awaitable, Callable
from typing import Any

import httpx
from fastapi import FastAPI, Request, Response

DEFAULT_SERVICE_NAME = "learnagement-api"
TelemetryExporter = Callable[[str, dict[str, Any]], None]


def parse_otlp_endpoint(raw: str | None) -> str | None:
    """Retourne l'URL du collecteur OTLP normalisée, ou None si désactivée."""
    if raw is None:
        return None
    cleaned = raw.strip().rstrip("/")
    return cleaned or None


def _route_template(request: Request) -> str:
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    if isinstance(path, str) and path.startswith("/"):
        return path
    return request.url.path


def build_span_payload(
    *,
    service_name: str,
    method: str,
    route: str,
    status_code: int,
    start_ns: int,
    end_ns: int,
    trace_id: str,
    span_id: str,
) -> dict[str, Any]:
    """Construit un payload OTLP/HTTP JSON pour une trace HTTP sans données personnelles."""
    return {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": [{"key": "service.name", "value": {"stringValue": service_name}}]
                },
                "scopeSpans": [
                    {
                        "scope": {"name": "learnagement.api.http"},
                        "spans": [
                            {
                                "traceId": trace_id,
                                "spanId": span_id,
                                "name": f"{method} {route}",
                                "kind": 2,
                                "startTimeUnixNano": str(start_ns),
                                "endTimeUnixNano": str(end_ns),
                                "attributes": [
                                    {
                                        "key": "http.request.method",
                                        "value": {"stringValue": method},
                                    },
                                    {"key": "http.route", "value": {"stringValue": route}},
                                    {
                                        "key": "http.response.status_code",
                                        "value": {"intValue": status_code},
                                    },
                                ],
                            }
                        ],
                    }
                ],
            }
        ]
    }


def build_metric_payload(
    *,
    service_name: str,
    method: str,
    route: str,
    status_code: int,
    duration_ms: float,
    timestamp_ns: int,
) -> dict[str, Any]:
    """Construit un payload OTLP/HTTP JSON pour la durée et le comptage des requêtes."""
    attributes = [
        {"key": "http.request.method", "value": {"stringValue": method}},
        {"key": "http.route", "value": {"stringValue": route}},
        {"key": "http.response.status_code", "value": {"intValue": status_code}},
    ]
    return {
        "resourceMetrics": [
            {
                "resource": {
                    "attributes": [{"key": "service.name", "value": {"stringValue": service_name}}]
                },
                "scopeMetrics": [
                    {
                        "scope": {"name": "learnagement.api.http"},
                        "metrics": [
                            {
                                "name": "http.server.request.duration",
                                "unit": "ms",
                                "gauge": {
                                    "dataPoints": [
                                        {
                                            "timeUnixNano": str(timestamp_ns),
                                            "asDouble": round(duration_ms, 3),
                                            "attributes": attributes,
                                        }
                                    ]
                                },
                            }
                        ],
                    }
                ],
            }
        ]
    }


def _default_exporter(endpoint: str) -> TelemetryExporter:
    def _send(path: str, payload: dict[str, Any]) -> None:
        try:
            httpx.post(f"{endpoint}{path}", json=payload, timeout=1.0)
        except Exception:
            # La télémétrie ne doit jamais interrompre une requête HTTP.
            return

    return _send


def init_telemetry(
    app: FastAPI,
    endpoint: str | None = None,
    service_name: str | None = None,
    exporter: TelemetryExporter | None = None,
) -> bool:
    """Active le middleware OTLP si `OTEL_EXPORTER_OTLP_ENDPOINT` est défini ; sinon no-op."""
    raw_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT") if endpoint is None else endpoint
    resolved_endpoint = parse_otlp_endpoint(raw_endpoint)
    if resolved_endpoint is None:
        return False

    resolved_service = (
        service_name or os.getenv("OTEL_SERVICE_NAME", "").strip() or DEFAULT_SERVICE_NAME
    )
    send = exporter or _default_exporter(resolved_endpoint)

    @app.middleware("http")
    async def otel_http_middleware(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        start_ns = time.time_ns()
        start_perf = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            end_ns = time.time_ns()
            duration_ms = (time.perf_counter() - start_perf) * 1000.0
            route = _route_template(request)
            trace_id = secrets.token_hex(16)
            span_id = secrets.token_hex(8)
            try:
                send(
                    "/v1/traces",
                    build_span_payload(
                        service_name=resolved_service,
                        method=request.method,
                        route=route,
                        status_code=status_code,
                        start_ns=start_ns,
                        end_ns=end_ns,
                        trace_id=trace_id,
                        span_id=span_id,
                    ),
                )
                send(
                    "/v1/metrics",
                    build_metric_payload(
                        service_name=resolved_service,
                        method=request.method,
                        route=route,
                        status_code=status_code,
                        duration_ms=duration_ms,
                        timestamp_ns=end_ns,
                    ),
                )
            except Exception:
                pass

    return True
