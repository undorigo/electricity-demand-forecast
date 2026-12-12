"""Marks the repository root, so tests can `from src import ...` without installing anything.

Tests marked `slow` train the full models (about 25 minutes each) and are skipped
unless pytest runs with `--run-slow` (`just test-slow`).
"""

import pytest


def pytest_addoption(parser):
    parser.addoption("--run-slow", action="store_true", help="also run the slow tests")


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: trains the full models; run with --run-slow")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-slow"):
        return
    skip = pytest.mark.skip(reason="slow: run with --run-slow")
    for item in items:
        if "slow" in item.keywords:
            item.add_marker(skip)
