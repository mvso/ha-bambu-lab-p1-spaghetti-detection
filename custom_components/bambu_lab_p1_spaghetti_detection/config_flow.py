from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry, OptionsFlow
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from .const import (
    ACTION_PAUSE,
    ACTION_STOP,
    ACTION_WARN,
    CONF_AUTO_LIGHT,
    CONF_CAMERA,
    CONF_CAMERA_2,
    CONF_ENABLED,
    CONF_FAILURE_ACTION,
    CONF_FREQUENCY,
    CONF_HA_HOST,
    CONF_LIGHT,
    CONF_NOTIFICATION,
    CONF_NOTIFY_SERVICE,
    CONF_OBICO_HOST,
    CONF_OBICO_TOKEN,
    CONF_PAUSE_BUTTON,
    CONF_POWER_SWITCH,
    CONF_PRINT_STATUS,
    CONF_RESUME_BUTTON,
    CONF_STAGE,
    CONF_STOP_BUTTON,
    DEFAULT_FREQUENCY,
    DEFAULT_NOTIFY_SERVICE,
    DOMAIN,
    FAILURE_ACTIONS,
    FREQUENCIES,
    NOTIFICATION_NONE,
    NOTIFICATION_STANDARD,
    NOTIFICATIONS,
)
from .ml_client import MLAuthError, MLNoSecretError, MLServerError, async_predict

_LOGGER = logging.getLogger(__name__)

# What must be filled in when the detection is turned on.
REQUIRED_FIELDS = (CONF_OBICO_HOST, CONF_OBICO_TOKEN, CONF_CAMERA, CONF_PRINT_STATUS, CONF_STAGE)


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(
            self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        return self.async_create_entry(title="Bambu Lab P1 - Spaghetti Detection", data={})

    @staticmethod
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return SpaghettiOptionsFlow()


def _is_url(value: str) -> bool:
    return value.startswith(("http://", "https://")) and len(value.split("//", 1)[1]) > 0


class SpaghettiOptionsFlow(OptionsFlow):
    """The settings of the built-in detection."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = self._clean(user_input)
            errors = await self._async_validate(user_input)
            if not errors:
                return self.async_create_entry(data=user_input)

        values = user_input if user_input is not None else dict(self.config_entry.options)
        return self.async_show_form(step_id="init", data_schema=self._schema(values), errors=errors)

    @staticmethod
    def _clean(user_input: dict[str, Any]) -> dict[str, Any]:
        """Remove empty values and stray spaces."""
        cleaned: dict[str, Any] = {}
        for key, value in user_input.items():
            if isinstance(value, str):
                value = value.strip()
            if value in (None, "", []):
                continue
            cleaned[key] = value
        return cleaned

    async def _async_validate(self, user_input: dict[str, Any]) -> dict[str, str]:
        """Check the settings. Nothing is checked as long as the detection is turned off."""
        if not user_input.get(CONF_ENABLED):
            return {}

        errors = {key: "required" for key in REQUIRED_FIELDS if not user_input.get(key)}
        for key in (CONF_OBICO_HOST, CONF_HA_HOST):
            value = user_input.get(key)
            if value and not _is_url(value):
                errors[key] = "invalid_url"

        # The notification needs a service that exists.
        if user_input.get(CONF_NOTIFICATION, NOTIFICATION_STANDARD) != NOTIFICATION_NONE:
            service = user_input.get(CONF_NOTIFY_SERVICE)
            if not service:
                errors[CONF_NOTIFY_SERVICE] = "required"
            else:
                domain, _, name = service.partition(".")
                if not self.hass.services.has_service(domain, name):
                    errors[CONF_NOTIFY_SERVICE] = "notify_service_not_found"

        # Pausing or stopping needs the button for it.
        action = user_input.get(CONF_FAILURE_ACTION, ACTION_WARN)
        if action == ACTION_PAUSE and not user_input.get(CONF_PAUSE_BUTTON):
            errors[CONF_PAUSE_BUTTON] = "button_needed"
        if action == ACTION_STOP and not user_input.get(CONF_STOP_BUTTON):
            errors[CONF_STOP_BUTTON] = "button_needed"
        if errors:
            return errors

        try:
            await async_predict(self.hass, user_input[CONF_OBICO_HOST], user_input[CONF_OBICO_TOKEN])
        except MLAuthError:
            errors[CONF_OBICO_TOKEN] = "invalid_auth"
        except MLNoSecretError:
            errors[CONF_OBICO_TOKEN] = "no_secret"
        except MLServerError as err:
            _LOGGER.debug("Connection test failed: %s", err)
            errors[CONF_OBICO_HOST] = "cannot_connect"
        return errors

    def _notify_services(self) -> list[str]:
        """The notification services that exist, with the usual one first."""
        names = self.hass.services.async_services_for_domain("notify")
        found = {f"notify.{name}" for name in names}
        return [DEFAULT_NOTIFY_SERVICE] + sorted(found - {DEFAULT_NOTIFY_SERVICE})

    def _schema(self, values: dict[str, Any]) -> vol.Schema:
        def suggested(key: str) -> dict[str, Any]:
            return {"suggested_value": values.get(key)}

        def entity(domain: str, integration: str | None = None) -> selector.EntitySelector:
            config = {"domain": domain}
            if integration:
                config["integration"] = integration
            return selector.EntitySelector(selector.EntitySelectorConfig(**config))

        def choice(options: tuple[str, ...], key: str) -> selector.SelectSelector:
            return selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(options), mode=selector.SelectSelectorMode.DROPDOWN, translation_key=key
                )
            )

        return vol.Schema(
            {
                vol.Required(CONF_ENABLED, default=bool(values.get(CONF_ENABLED, False))): selector.BooleanSelector(),
                vol.Optional(CONF_OBICO_HOST, description=suggested(CONF_OBICO_HOST)): selector.TextSelector(),
                vol.Optional(CONF_OBICO_TOKEN, description=suggested(CONF_OBICO_TOKEN)): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Optional(CONF_HA_HOST, description=suggested(CONF_HA_HOST)): selector.TextSelector(),
                vol.Optional(CONF_CAMERA, description=suggested(CONF_CAMERA)): entity("camera"),
                vol.Optional(CONF_CAMERA_2, description=suggested(CONF_CAMERA_2)): entity("camera"),
                vol.Optional(CONF_PRINT_STATUS, description=suggested(CONF_PRINT_STATUS)): entity("sensor"),
                vol.Optional(CONF_STAGE, description=suggested(CONF_STAGE)): entity("sensor"),
                vol.Optional(CONF_LIGHT, description=suggested(CONF_LIGHT)): entity("light"),
                vol.Required(
                    CONF_AUTO_LIGHT, default=bool(values.get(CONF_AUTO_LIGHT, True))
                ): selector.BooleanSelector(),
                vol.Required(
                    CONF_FREQUENCY, default=str(values.get(CONF_FREQUENCY) or DEFAULT_FREQUENCY)
                ): choice(FREQUENCIES, "frequency"),
                vol.Required(
                    CONF_NOTIFICATION, default=values.get(CONF_NOTIFICATION, NOTIFICATION_STANDARD)
                ): choice(NOTIFICATIONS, "notification_settings"),
                vol.Optional(
                    CONF_NOTIFY_SERVICE,
                    description={"suggested_value": values.get(CONF_NOTIFY_SERVICE, DEFAULT_NOTIFY_SERVICE)},
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=self._notify_services(),
                        custom_value=True,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Required(
                    CONF_FAILURE_ACTION, default=values.get(CONF_FAILURE_ACTION, ACTION_WARN)
                ): choice(FAILURE_ACTIONS, "failure_action"),
                vol.Optional(CONF_PAUSE_BUTTON, description=suggested(CONF_PAUSE_BUTTON)): entity("button", "bambu_lab"),
                vol.Optional(CONF_RESUME_BUTTON, description=suggested(CONF_RESUME_BUTTON)): entity("button", "bambu_lab"),
                vol.Optional(CONF_STOP_BUTTON, description=suggested(CONF_STOP_BUTTON)): entity("button", "bambu_lab"),
                vol.Optional(CONF_POWER_SWITCH, description=suggested(CONF_POWER_SWITCH)): entity("switch"),
            }
        )
