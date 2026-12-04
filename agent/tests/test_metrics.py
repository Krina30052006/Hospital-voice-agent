import httpx
import pytest

from metrics import CallMetricsTracker, TurnMetrics


@pytest.mark.asyncio
async def test_metrics_post_and_cost_math():
    posted = []

    def handler(request: httpx.Request) -> httpx.Response:
        posted.append(request.url.path)
        return httpx.Response(200, json={"success": True, "data": {"ingested": True}, "error": None})

    tracker = CallMetricsTracker("call-m1", base_url="http://testserver", transport=httpx.MockTransport(handler))
    turn = TurnMetrics(
        turn=1,
        transcript="What are OPD timings?",
        intent="faq",
        route="fast",
        stt_ms=150,
        llm_ttft_ms=300,
        llm_total_ms=600,
        tts_first_audio_ms=120,
        turn_latency_ms=950,
        tokens_in=2000,
        tokens_cached=1000,
        tokens_out=100,
        tts_chars=100,
    )
    ok = await tracker.post_turn(turn)
    assert ok is True
    assert posted == ["/calls/call-m1/events"]

    rates = {
        "stt_per_minute_usd": 0.004,
        "llm_input_per_1m_usd": 0.15,
        "llm_cached_per_1m_usd": 0.0375,
        "llm_output_per_1m_usd": 0.60,
        "tts_per_1k_chars_usd": 0.015,
        "transport_per_minute_usd": 0.004,
        "allocated_infra_per_call_usd": 0.001,
    }
    # 1*0.004 + (1000/1e6)*0.15 + (1000/1e6)*0.0375 + (100/1e6)*0.60 + (100/1000)*0.015 + 1*0.004 + 0.001
    # = 0.004 + 0.00015 + 0.0000375 + 0.00006 + 0.0015 + 0.004 + 0.001 = 0.0107475 -> 0.010748
    assert tracker.compute_cost(duration_minutes=1.0, pricing=rates) == pytest.approx(0.010748)
