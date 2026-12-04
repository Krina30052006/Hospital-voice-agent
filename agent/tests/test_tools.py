import httpx
import pytest

from tools import HospitalToolClient, new_idempotency_key


@pytest.mark.asyncio
async def test_timeout_then_success_on_retry_uses_same_idempotency_key():
    seen_keys: list[str] = []
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        body = request.read().decode("utf-8")
        seen_keys.append(body)
        if call_count == 1:
            raise httpx.ReadTimeout("Simulated timeout")
        return httpx.Response(
            200,
            json={
                "success": True,
                "data": {"appointment": {"id": "appt_1"}, "readback_verified": True},
                "error": None,
            },
        )

    client = HospitalToolClient(
        base_url="http://testserver",
        call_id="c1",
        session_token="tok",
        transport=httpx.MockTransport(handler),
    )
    idem = new_idempotency_key()
    res = await client.call(
        "book_appointment",
        {"patient_id": "pat_001", "slot_id": "s1", "service_id": "svc_new"},
        idempotency_key=idem,
    )
    assert res.success is True
    assert res.readback_verified is True
    assert call_count == 2
    assert len(seen_keys) == 2
    assert idem in seen_keys[0] and idem in seen_keys[1]


@pytest.mark.asyncio
async def test_persistent_timeout_never_returns_success():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Persistent timeout")

    client = HospitalToolClient(
        base_url="http://testserver",
        call_id="c2",
        transport=httpx.MockTransport(handler),
    )
    res = await client.call("book_appointment", {"slot_id": "s1"}, idempotency_key="k1")
    assert res.success is False
    assert res.readback_verified is False
    assert res.error_code == "TIMEOUT"


@pytest.mark.asyncio
async def test_fault_injection_hooks():
    t_client = HospitalToolClient(fault_mode="timeout")
    assert (await t_client.call("book_appointment", {})).error_code == "TIMEOUT"

    c_client = HospitalToolClient(fault_mode="slot_conflict")
    assert (await c_client.call("book_appointment", {})).error_code == "SLOT_UNAVAILABLE"

    h_client = HospitalToolClient(fault_mode="transfer_unavailable")
    res = await h_client.call("transfer_to_human", {"summary": "help"})
    assert res.data["status"] == "unavailable"
