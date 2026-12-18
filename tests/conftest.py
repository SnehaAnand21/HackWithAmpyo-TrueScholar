"""Shared pytest fixtures for unit and integration tests."""

import pytest

from app.config import get_settings
from app.core.model_manager import ModelManager


@pytest.fixture(scope="session")
def settings():
    return get_settings()


@pytest.fixture(scope="session")
def shared_model_manager(settings):
    """Load real local ML models once per test session (skip ML-dependent tests if offline/missing)."""
    mm = ModelManager(settings)
    mm.load_all()
    return mm
