"""Test helpers shared by every Python package.

Responses come from ../fixtures, the same files the TypeScript tests use.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "responses"
FAKE_KEY = "test-key-0123456789abcdef"  # obviously fake; asserted absent from output


def load_fixture(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / f"{name}.json").read_text())
    return data


def fixture_response(name: str) -> httpx.Response:
    body = load_fixture(name)
    status = int(body["status"]) if name.startswith("error-") else 200
    return httpx.Response(status, json=body)


@pytest.fixture
def api_key(monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setenv("ZYTE_API_KEY", FAKE_KEY)
    return FAKE_KEY


@pytest.fixture
def fixture() -> Callable[[str], dict[str, Any]]:
    return load_fixture
