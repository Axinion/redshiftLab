"""All tests default to offline execution."""

from pathlib import Path

import pytest

from redshiftlab.config import load_config

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("REDSHIFTLAB_OFFLINE", "1")


@pytest.fixture
def cfg():
    return load_config(ROOT / "configs/probe.yaml")


@pytest.fixture
def payload():
    return (ROOT / "tests/fixtures/synthetic_probe.csv").read_bytes()
