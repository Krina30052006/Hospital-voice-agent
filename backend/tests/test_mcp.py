import pytest

from app.mcp_server.server import (
    book_appointment,
    cancel_appointment,
    check_availability,
    get_my_appointments,
    list_departments_and_doctors,
    log_emergency_escalation,
    mcp,
    reschedule_appointment,
    search_kb,
    transfer_to_human,
    verify_patient,
)
from tests.test_api import _FakeDB


@pytest.mark.asyncio
async def test_mcp_lists_all_10_tools():
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    expected = {
        "search_kb",
        "list_departments_and_doctors",
        "check_availability",
        "verify_patient",
        "book_appointment",
        "reschedule_appointment",
        "cancel_appointment",
        "get_my_appointments",
        "transfer_to_human",
        "log_emergency_escalation",
    }
    assert expected.issubset(names)


@pytest.mark.asyncio
async def test_mcp_tools_end_to_end():
    db = _FakeDB()

    cat = await list_departments_and_doctors(db=db)
    assert cat["success"] is True
    assert len(cat["data"]["departments"]) == 1

    avail = await check_availability("dept_cardiology", db=db)
    assert avail["success"] is True
    assert len(avail["data"]) == 2

    ver = await verify_patient("9820100001", "1988-04-12", "mcp-call-1", db=db)
    assert ver["success"] is True
    token = ver["data"]["session_token"]

    booked = await book_appointment("pat_001", "s1", "svc_new", "mcp-idem-1", token, "mcp-call-1", db=db)
    assert booked["success"] is True
    assert booked["data"]["readback_verified"] is True
    appt_id = booked["data"]["appointment"]["id"]

    mine = await get_my_appointments("pat_001", token, db=db)
    assert mine["success"] is True
    assert len(mine["data"]["appointments"]) == 1

    resched = await reschedule_appointment(appt_id, "s2", True, "mcp-idem-r1", token, "mcp-call-1", db=db)
    assert resched["success"] is True
    assert resched["data"]["readback_verified"] is True

    cancelled = await cancel_appointment(appt_id, True, token, "mcp-call-1", db=db)
    assert cancelled["success"] is True
    assert cancelled["data"]["readback_verified"] is True

    kb = await search_kb("OPD timings", db=db)
    assert kb["success"] is True

    handoff = await transfer_to_human("mcp-call-1", "Cardiology", "Caller asked for staff", db=db)
    assert handoff["success"] is True

    emg = await log_emergency_escalation("mcp-call-1", "I have chest pain", db=db)
    assert emg["success"] is True
    assert emg["data"]["priority"] == "high"
