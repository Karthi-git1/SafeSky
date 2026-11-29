"""Pytest configuration for SafeSky backend tests."""

import os
import sys
from pathlib import Path

os.environ["APP_ENV"] = "test"
os.environ["GROQ_API_KEY"] = ""
os.environ["MONGODB_URI"] = ""

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.cache import api_cache


@pytest.fixture(autouse=True)
def clear_cache_before_test():
    api_cache.clear()
    yield
    api_cache.clear()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client

