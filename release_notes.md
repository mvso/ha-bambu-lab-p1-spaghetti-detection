### V2.0.0

> ### Breaking Change
> The blueprint is removed. The detection is done by the integration and set up under **Configure** on it. Turn off
> or delete the automation made from the blueprint, and fill in the settings. See *Moving from the blueprint* in the
> README. The old default secret `obico_api_secret` is still not accepted by the ML server.

- Notifications (standard or critical, with the picture and the Resume and Stop buttons) and pausing or stopping the
  printer on a failure are now part of the built-in detection, with the buttons of the notification working from the
  phone.
- The notification service is checked when the settings are saved, and pausing or stopping needs its button. *Warn
  only* is the default, so nothing is done to the printer unless it is chosen.
- The printer power switch and the second camera of the dashboard are settings of the integration.
- The entity ID of the last notify time entity now has the datetime domain it always should have had. Home Assistant
  2027.5 would stop accepting the old one. The entity is the same one as before.
- The status sensor shows what was done about the last failure, and a warning if an automation made from the old
  blueprint is still on.

### V1.5.0

- The integration can do the detection itself, without the blueprint. It is set up under **Configure** on the
  integration, where the address and secret of the ML server are tested when you save. It is turned off until you turn
  it on.
- A new sensor shows the status of the detection and the reason for an error.
- A failure is reported as the event `bambu_lab_p1_spaghetti_detection_failure_detected`. Notifications and the pause
  and stop of the printer are not part of the built-in detection yet, so keep using the blueprint for those.
- The detection only runs while a print is running. Its timer is started and stopped by the print status, so nothing
  wakes up while the printer is idle.
- The values of the detection are remembered over a restart of Home Assistant.
- The `predict` action uses the same client, and Home Assistant's shared connection.

### V1.4.2

- Fixed the dashboard not finding the power switch and second camera of the blueprint on newer Home Assistant versions.
  Home Assistant 2026.11 keeps the saved blueprint inputs in another place than before, and the dashboard looks in both.

### V1.4.1

- The picture at the top of the printer dashboard always shows the second camera set in the blueprint, also when that
  camera is unavailable at the moment. Before, the printer's own camera was shown instead.

### V1.4.0

- The power plug card and the picture behind the dashboard overview now come from the blueprint's new optional inputs
  Printer Power Switch and Second Camera Entity, instead of fixed entities in the code.
- The blueprint has an optional second camera. Both cameras are analysed and the highest detection score counts. If one
  camera fails the other one is still used, and the notification shows the picture of the camera with the highest score.
- Tests that run the blueprint's detection steps against fake services.

### V1.3.0

- The printer view of the dashboard is now laid out in sections from left to right, with an overview picture of the
  camera and the key values of the printer first.
- Optional cards for a power plug and an external camera, shown only when those entities exist.

### V1.2.0

- The integration adds a printer dashboard to the sidebar, with the camera, print progress, temperatures, AMS and
  filament. The entities of your printer are found automatically.
- New `generate_dashboard` action that returns the same dashboard for pasting into a dashboard of your own.

### V1.1.1

> ### Breaking Change
> The ML server no longer has a default secret and rejects the old value `obico_api_secret`. Set a secret of your own
> in the addon configuration (or `ML_API_TOKEN` for docker) and enter the same value in the automation.

- The configured secret is now actually enforced by the addon.
- The addon and the standalone container are built from this repository instead of prebuilt images, with pinned
  Darknet sources and checksum-verified model weights.
- Updated Python dependencies, and the server no longer runs as root.
- The server only fetches `http`/`https` images of at most 20 MB.

### V1.1.0

> ### Breaking Change
> Image entity of ha-bambulab no longer works due to a change in official Bambu Lab APIs. Make sure to update [ha-bambulab](https://github.com/greghesp/ha-bambulab) integration to v2.0.23 or higher version.

- Spaghetti Detection automation is now compatible with all Bambu Lab printers supported by ha-bambulab integration!
  - X1 Series
  - P1 Series
  - A1 Series
- Third party cameras can also be used for detecting failures now!

### V1.0.0
- Initial release