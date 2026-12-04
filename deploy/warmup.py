import os
import sys
import httpx

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000").rstrip("/")


def main() -> int:
    try:
        resp = httpx.get(f"{BACKEND_URL}/health", timeout=5.0)
        print(f"Backend /health -> {resp.status_code}: {resp.json()}")
        return 0 if resp.status_code == 200 else 1
    except Exception as exc:
        print(f"Warmup failed: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
