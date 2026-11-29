"""0.10.2, dernière version : Entity Inventory devient Entity Brief."""

from __future__ import annotations

from pathlib import Path

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.components import persistent_notification
from homeassistant.const import EVENT_COMPONENT_LOADED
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from custom_components.entity_inventory.const import CONF_OUTPUT_PATH, DOMAIN
from custom_components.entity_inventory.migration import ISSUE_INSTALL, ISSUE_REMOVE

pytestmark = pytest.mark.migration


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


def _issue(hass: HomeAssistant, issue_id: str):
    return ir.async_get(hass).async_get_issue(DOMAIN, issue_id)


async def _setup(hass: HomeAssistant, tmp_path: Path, **data) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, data=data, options={CONF_OUTPUT_PATH: str(tmp_path / "e.yaml")}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_install_then_remove(hass: HomeAssistant, tmp_path: Path) -> None:
    sent = []
    hass.services.async_register("notify", "send_message", lambda call: sent.append(call.data))
    hass.states.async_set("notify.iphone", "unknown")
    entry = await _setup(hass, tmp_path, admin_notify_target="notify.iphone")
    await hass.async_block_till_done()

    issue = _issue(hass, ISSUE_INSTALL)
    assert issue is not None and not issue.is_fixable
    assert issue.learn_more_url.endswith("/ha-entity-brief")
    assert _issue(hass, ISSUE_REMOVE) is None
    notifications = persistent_notification._async_get_or_create_notifications(hass)
    assert f"{DOMAIN}_moved_{entry.entry_id}" in notifications
    assert len(sent) == 1 and "Entity Brief" in sent[0]["title"]

    # Entity Brief arrive : étape suivante, un seul nouveau message
    hass.config.components.add("entity_brief")
    hass.bus.async_fire(EVENT_COMPONENT_LOADED, {"component": "entity_brief"})
    await hass.async_block_till_done()
    assert _issue(hass, ISSUE_INSTALL) is None
    assert _issue(hass, ISSUE_REMOVE) is not None
    assert len(sent) == 2

    # Redémarrage dans la même situation : pas de relance
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(sent) == 2

    # Suppression d'Entity Inventory : plus rien
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert _issue(hass, ISSUE_REMOVE) is None


async def test_still_exports(hass: HomeAssistant, tmp_path: Path) -> None:
    """La dernière version fonctionne comme avant."""
    await _setup(hass, tmp_path)
    await hass.services.async_call(DOMAIN, "export", {}, blocking=True)
    assert (tmp_path / "e.yaml").exists()
