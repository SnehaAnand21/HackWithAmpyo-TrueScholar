"""Generate genuine sample_response_shared.json from the live FastAPI pipeline."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from app.main import create_app


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    req_path = root / "integration" / "sample_request_shared.json"
    out_path = root / "integration" / "sample_response_shared.json"
    payload = json.loads(req_path.read_text(encoding="utf-8"))

    app = create_app(preload_models=True)
    with TestClient(app) as client:
        resp = client.post("/verify", json=payload)
        resp.raise_for_status()
        out_path.write_text(json.dumps(resp.json(), indent=2), encoding="utf-8")
        print(
            f"Saved genuine response -> {out_path} "
            f"(verdict={resp.json()['trust_verdict']}, score={resp.json()['reliability_score']}, "
            f"latency={resp.json()['processing_time_ms']}ms)"
        )


if __name__ == "__main__":
    main()
