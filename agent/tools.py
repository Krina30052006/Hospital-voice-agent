import time
import uuid
from typing import Any

import httpx

from config import agent_settings
from providers.base import ToolResult


def new_idempotency_key() -> str:
    return f"idem_{uuid.uuid4().hex[:12]}"


class HospitalToolClient:
    """Resilient tool client with timeout, single retry with same idempotency_key, and fault injection."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        call_id: str = "unknown",
        session_token: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        fault_mode: str | None = None,
    ):
        self.base_url = (base_url or agent_settings.BACKEND_URL).rstrip("/")
        self.api_key = api_key or agent_settings.AGENT_API_KEY
        self.call_id = call_id
        self.session_token = session_token
        self.transport = transport
        self.fault_mode = fault_mode

    def _headers(self) -> dict[str, str]:
        h = {"X-Agent-Key": self.api_key, "X-Call-Id": self.call_id}
        if self.session_token:
            h["X-Session-Token"] = self.session_token
        return h

    def _route(self, name: str, args: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
        if name == "list_departments_and_doctors":
            return "GET", "/departments", {}
        if name == "check_availability":
            return "GET", "/availability", args
        if name == "verify_patient":
            return "POST", "/auth/verify", args
        if name == "book_appointment":
            return "POST", "/appointments", args
        if name == "reschedule_appointment":
            appt_id = args.get("appointment_id", "")
            return "POST", f"/appointments/{appt_id}/reschedule", args
        if name == "cancel_appointment":
            appt_id = args.get("appointment_id", "")
            return "POST", f"/appointments/{appt_id}/cancel", args
        if name == "get_my_appointments":
            return "GET", "/appointments", args
        if name == "search_kb":
            return "POST", "/kb/search", args
        if name == "transfer_to_human":
            return "POST", "/handoff", args
        if name == "log_emergency_escalation":
            return "POST", "/emergency/log", args
        raise ValueError(f"Unknown tool: {name}")

    async def call(
        self,
        name: str,
        args: dict[str, Any],
        *,
        timeout: float | None = None,
        idempotency_key: str | None = None,
    ) -> ToolResult:
        t0 = time.perf_counter()
        eff_timeout = timeout or agent_settings.TOOL_TIMEOUT_SECONDS

        if self.fault_mode == "timeout":
            return ToolResult(
                success=False,
                error_code="TIMEOUT",
                readback_verified=False,
                latency_ms=(time.perf_counter() - t0) * 1000,
            )
        if self.fault_mode == "slot_conflict" and name in ("book_appointment", "reschedule_appointment"):
            return ToolResult(
                success=False,
                error_code="SLOT_UNAVAILABLE",
                readback_verified=False,
                latency_ms=(time.perf_counter() - t0) * 1000,
            )
        if self.fault_mode == "transfer_unavailable" and name == "transfer_to_human":
            return ToolResult(
                success=True,
                data={"status": "unavailable", "summary": args.get("summary", "")},
                latency_ms=(time.perf_counter() - t0) * 1000,
            )

        payload = dict(args)
        if idempotency_key:
            payload["idempotency_key"] = idempotency_key

        method, path, body_or_params = self._route(name, payload)
        attempts = 1 + agent_settings.TOOL_RETRY_COUNT

        async with httpx.AsyncClient(
            base_url=self.base_url, timeout=eff_timeout, transport=self.transport
        ) as client:
            for attempt in range(attempts):
                try:
                    if method == "GET":
                        resp = await client.get(path, params=body_or_params, headers=self._headers())
                    else:
                        resp = await client.post(path, json=body_or_params, headers=self._headers())

                    if resp.status_code >= 500 and attempt < attempts - 1:
                        continue

                    data = resp.json()
                    latency = (time.perf_counter() - t0) * 1000
                    if data.get("success"):
                        inner = data.get("data") or {}
                        return ToolResult(
                            success=True,
                            data=inner,
                            readback_verified=bool(inner.get("readback_verified", False)),
                            latency_ms=latency,
                        )
                    err_obj = data.get("error") or {}
                    return ToolResult(
                        success=False,
                        data=data.get("data"),
                        error_code=err_obj.get("code", "BACKEND_ERROR"),
                        readback_verified=False,
                        latency_ms=latency,
                    )
                except httpx.TimeoutException:
                    if attempt < attempts - 1:
                        continue
                    return ToolResult(
                        success=False,
                        error_code="TIMEOUT",
                        readback_verified=False,
                        latency_ms=(time.perf_counter() - t0) * 1000,
                    )
                except Exception:
                    return ToolResult(
                        success=False,
                        error_code="BACKEND_ERROR",
                        readback_verified=False,
                        latency_ms=(time.perf_counter() - t0) * 1000,
                    )

        return ToolResult(
            success=False,
            error_code="TIMEOUT",
            readback_verified=False,
            latency_ms=(time.perf_counter() - t0) * 1000,
        )
