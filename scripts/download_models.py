"""Download local open-weight models for strict offline inference.

Usage:
    python scripts/download_models.py
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings


def main() -> None:
    settings = get_settings()
    print(f"Downloading embedding model: {settings.embedding_model_name}")
    from sentence_transformers import SentenceTransformer

    SentenceTransformer(settings.embedding_model_name, device="cpu")
    print("  -> Embedding model cached locally.")

    print(f"Downloading NLI model: {settings.nli_model_name}")
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    AutoTokenizer.from_pretrained(settings.nli_model_name)
    AutoModelForSequenceClassification.from_pretrained(settings.nli_model_name)
    print("  -> DeBERTa NLI model cached locally.")

    print("\nAll local open-weight models downloaded successfully!")
    print("You can now set HF_LOCAL_ONLY=true in .env for 100% offline inference.")


if __name__ == "__main__":
    main()
