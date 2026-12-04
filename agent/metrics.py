from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import httpx

from config import agent_settings

PRICING_PATH = Path(__file__).resolve().parent.parent / "config" / "pricing.yaml"


def load_pricing(path: Path = PRICING_PATH) -> dict[str, float]:
    rates = {
        "stt_per_minute_usd": 0.0043,
        "llm_input_per_1m_usd": 0.15,
        "llm_cached_per_1m_usd": 0.0375,
        "llm_output_per_1m_usd": 0.60,
        "tts_per_1k_chars_usd": 0.015,
        "transport_per_minute_usd": 0.004,
        "allocated_infra_per_call_usd": 0.001,
    }
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or ":" not in line:
                continue
            k, v = line.split(":", 1)
            try:
                rates[k.strip()] = float(v.strip())
            except ValueError:
                pass
    return rates


@dataclass
class TurnMetrics:
    turn: int
    transcript: str
    intent: str = "unknown"
    route: str = "fast"
    tools: list[dict[str, Any]] = field(default_factory=list)
    stt_ms: float = 0.0
    llm_ttft_ms: float = 0.0
    llm_total_ms: float = 0.0
    tts_first_audio_ms: float = 0.0
    turn_latency_ms: float = 0.0
    tokens_in: int = 0
    tokens_cached: int = 0
    tokens_out: int = 0
    tts_chars: int = 0
    barge_in: bool = False


class CallMetricsTracker:
    def __init__(
        self,
        call_id: str,
        base_url: str | None = None,
        api_key: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.call_id = call_id
        self.base_url = (base_url or agent_settings.BACKEND_URL).rstrip("/")
        self.api_key = api_key or agent_settings.AGENT_API_KEY
        self.transport = transport
        self.turns: list[TurnMetrics] = []

    def record_turn(self, turn: TurnMetrics) -> None:
        self.turns.append(turn)

    async def post_turn(self, turn: TurnMetrics) -> bool:
        self.record_turn(turn)
        async with httpx.AsyncClient(
            base_url=self.base_url, timeout=4.0, transport=self.transport
        ) as client:
            resp = await client.post(
                f"/calls/{self.call_id}/events",
                json=asdict(turn),
                headers={"X-Agent-Key": self.api_key, "X-Call-Id": self.call_id},
            )
            return resp.status_code == 200

    def compute_cost(self, duration_minutes: float = 1.0, pricing: dict[str, float] | None = None) -> float:
        rates = pricing or load_pricing()
        tokens_in = sum(t.tokens_in for t in self.turns)
        tokens_cached = sum(t.tokens_cached for t in self.turns)
        tokens_out = sum(t.tokens_out for t in self.turns)
        tts_chars = sum(t.tts_chars for t in self.turns)
        uncached_in = max(0, tokens_in - tokens_cached)

        cost = (
            duration_minutes * rates["stt_per_minute_usd"]
            + (uncached_in / 1_000_000) * rates["llm_input_per_1m_usd"]
            + (tokens_cached / 1_000_000) * rates["llm_cached_per_1m_usd"]
            + (tokens_out / 1_000_000) * rates["llm_output_per_1m_usd"]
            + (tts_chars / 1_000) * rates["tts_per_1k_chars_usd"]
            + duration_minutes * rates["transport_per_minute_usd"]
            + rates["allocated_infra_per_call_usd"]
        )
        return round(cost, 6)
