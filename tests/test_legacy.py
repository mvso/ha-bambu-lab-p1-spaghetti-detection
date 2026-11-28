"""Finding an automation made from the old blueprint."""
from pathlib import Path
from types import SimpleNamespace

import pytest
from homeassistant.components.automation import DATA_COMPONENT
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.bambu_lab_p1_spaghetti_detection.legacy import (
    _entity_blueprint_inputs,
    blueprint_automation_is_on,
)

OLD_INPUTS = {"obico_host": "http://ml:3333", "printer_camera": "camera.printer"}
SAVED = {"use_blueprint": {"path": "x.yaml", "input": OLD_INPUTS}}
GENERATED = {"alias": "Bambu Lab - Spaghetti Detection", "triggers": [], "actions": []}


@pytest.mark.parametrize(
    "entity",
    [
        SimpleNamespace(raw_config=SAVED),  # where older versions keep the saved config
        SimpleNamespace(raw_config=GENERATED, _blueprint_inputs=SAVED),  # a loaded automation on newer versions
        SimpleNamespace(raw_config=GENERATED, _raw_blueprint_inputs=SAVED),  # one that failed to load
    ],
)
def test_the_inputs_are_found_wherever_home_assistant_keeps_them(entity) -> None:
    assert _entity_blueprint_inputs(entity) == OLD_INPUTS


@pytest.mark.parametrize(
    "entity",
    [
        SimpleNamespace(),
        SimpleNamespace(raw_config=None),
        SimpleNamespace(raw_config={}),
        SimpleNamespace(raw_config={"use_blueprint": "text"}),
        SimpleNamespace(raw_config={"use_blueprint": {"input": "text"}}),
    ],
)
def test_odd_data_gives_nothing(entity) -> None:
    assert _entity_blueprint_inputs(entity) is None


async def test_only_automations_of_the_old_blueprint_count(hass: HomeAssistant) -> None:
    other = {"use_blueprint": {"path": "y.yaml", "input": {"printer_power_switch": "switch.plug"}}}
    hass.data[DATA_COMPONENT] = SimpleNamespace(
        entities=[
            SimpleNamespace(entity_id="automation.other", raw_config=other),
            SimpleNamespace(entity_id="automation.plain", raw_config={}),
            SimpleNamespace(entity_id="automation.old", raw_config=SAVED),
        ]
    )
    for name in ("other", "plain"):
        hass.states.async_set(f"automation.{name}", "on")
    assert not blueprint_automation_is_on(hass)

    hass.states.async_set("automation.old", "off")
    assert not blueprint_automation_is_on(hass)
    hass.states.async_set("automation.old", "on")
    assert blueprint_automation_is_on(hass)


async def test_nothing_to_find_without_the_automation_component(hass: HomeAssistant) -> None:
    hass.data.pop(DATA_COMPONENT, None)
    assert not blueprint_automation_is_on(hass)


async def test_a_real_automation_is_found_and_follows_its_switch(hass: HomeAssistant) -> None:
    """Use Home Assistant's own automation and blueprint loading instead of stand-ins."""
    target = Path(hass.config.path("blueprints/automation/test/old.yaml"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        """
blueprint:
  name: Old spaghetti detection
  domain: automation
  input:
    obico_host:
      name: Host
    printer_camera:
      name: Camera
triggers:
  - trigger: time_pattern
    seconds: "/5"
actions: []
"""
    )
    assert await async_setup_component(
        hass,
        "automation",
        {"automation": {"use_blueprint": {"path": "test/old.yaml", "input": OLD_INPUTS}}},
    )
    await hass.async_block_till_done()

    entity_id = hass.states.async_entity_ids("automation")[0]
    assert blueprint_automation_is_on(hass)
    await hass.services.async_call("automation", "turn_off", {"entity_id": entity_id}, blocking=True)
    assert not blueprint_automation_is_on(hass)
