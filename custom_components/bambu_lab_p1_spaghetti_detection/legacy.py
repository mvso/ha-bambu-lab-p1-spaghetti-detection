"""The old blueprint, which the built-in detection replaces.

An automation made from it may still be there, and it uses the same values as the built-in
detection, so the two must not run together.
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


def _entity_blueprint_inputs(entity: Any) -> dict[str, Any] | None:
    """Return the blueprint inputs of an automation entity, or None.

    Home Assistant keeps the config the user saved, with its use_blueprint section, in a
    different place depending on the version: newer versions replace raw_config by the
    automation the blueprint produced, and only keep the saved config separately. Both places
    are tried.
    """
    for name in ("_blueprint_inputs", "raw_config", "_raw_blueprint_inputs"):
        config = getattr(entity, name, None)
        use = config.get("use_blueprint") if isinstance(config, dict) else None
        inputs = use.get("input") if isinstance(use, dict) else None
        if isinstance(inputs, dict):
            return inputs
    return None


def blueprint_automation_is_on(hass: HomeAssistant) -> bool:
    """Return whether an automation made from the old blueprint is turned on.

    Anything unexpected gives False, as this is only a warning.
    """
    try:
        from homeassistant.components.automation import DATA_COMPONENT

        component = hass.data.get(DATA_COMPONENT)
        for entity in list(component.entities) if component is not None else []:
            inputs = _entity_blueprint_inputs(entity)
            if inputs is None or "obico_host" not in inputs or "printer_camera" not in inputs:
                continue
            state = hass.states.get(entity.entity_id)
            if state is not None and state.state == "on":
                return True
    except Exception:  # noqa: BLE001
        _LOGGER.debug("Could not check the automations", exc_info=True)
    return False
