"""Export OpenAPI specification (integration/openapi.yaml) from FastAPI app."""

import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import create_app


def main() -> None:
    app = create_app(preload_models=False)
    spec = app.openapi()
    out_path = Path(__file__).resolve().parent.parent / "integration" / "openapi.yaml"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True), encoding="utf-8")
    print(f"Exported OpenAPI spec to {out_path}")


if __name__ == "__main__":
    main()
