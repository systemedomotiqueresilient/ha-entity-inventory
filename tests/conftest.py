"""Fixtures communes."""

from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def no_migration_notice(request):
    """0.10.2 : l'avis « Entity Inventory devient Entity Brief » n'est testé que dans
    test_migration.py ; ailleurs, il fausserait le décompte des alertes."""
    if request.node.get_closest_marker("migration"):
        yield
        return
    with patch("custom_components.entity_inventory.migration.async_check"):
        yield


def pytest_configure(config):
    config.addinivalue_line("markers", "migration: laisse l'avis de migration actif")
