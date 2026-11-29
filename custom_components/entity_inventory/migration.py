"""Dernière version : Entity Inventory devient Entity Brief (0.10.2).

Une autre intégration, publiée au Marketplace sous le même domaine
`entity_inventory`, empêche les deux de cohabiter. La suite s'appelle Entity Brief
(domaine `entity_brief`), au catalogue du Marketplace. Cette version fonctionne
exactement comme la 0.10.0 ; elle ajoute seulement :

- une réparation d'information, avec les étapes de la migration ;
- une notification persistante et, si un téléphone admin est choisi, un message,
  une seule fois par situation (Entity Brief absente, puis Entity Brief en place).

Rien n'est installé ni supprimé automatiquement : c'est l'occupant qui décide.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_COMPONENT_LOADED
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir

from .alerts import async_raise
from .const import DOMAIN

NEW_DOMAIN = "entity_brief"
REPOSITORY_URL = "https://github.com/systemedomotiqueresilient/ha-entity-brief"
ISSUE_INSTALL = "moved_install_entity_brief"
ISSUE_REMOVE = "moved_remove_entity_inventory"
ALERT_KEY = "moved"


def entity_brief_ready(hass: HomeAssistant) -> bool:
    """Entity Brief est configurée (au moins une entrée) ou chargée."""
    return (
        bool(hass.config_entries.async_entries(NEW_DOMAIN)) or NEW_DOMAIN in hass.config.components
    )


@callback
def async_check(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Pose la bonne réparation selon l'avancement de la migration."""
    ready = entity_brief_ready(hass)
    keep, drop = (ISSUE_REMOVE, ISSUE_INSTALL) if ready else (ISSUE_INSTALL, ISSUE_REMOVE)
    ir.async_delete_issue(hass, DOMAIN, drop)
    ir.async_create_issue(
        hass,
        DOMAIN,
        keep,
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=keep,
        learn_more_url=REPOSITORY_URL,
    )
    async_raise(hass, entry, ALERT_KEY, "remove" if ready else "install")


@callback
def async_watch(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Entity Brief vient d'être chargée : la réparation passe à l'étape suivante."""

    @callback
    def _loaded(event: Event) -> None:
        if event.data.get("component") == NEW_DOMAIN:
            async_check(hass, entry)

    entry.async_on_unload(hass.bus.async_listen(EVENT_COMPONENT_LOADED, _loaded))


@callback
def async_remove(hass: HomeAssistant) -> None:
    """Entity Inventory désinstallée : plus rien à signaler."""
    ir.async_delete_issue(hass, DOMAIN, ISSUE_INSTALL)
    ir.async_delete_issue(hass, DOMAIN, ISSUE_REMOVE)
