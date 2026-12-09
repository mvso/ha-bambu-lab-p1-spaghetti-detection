# Bambu Lab - Spaghetti Detection Integration

Upgrade your Bambu Lab 3D printer experience with the Home Assistant Spaghetti Detection Integration. This
integration leverages the power of both the [Bambu Lab Integration](https://github.com/greghesp/ha-bambulab) and
the [Obico](https://www.obico.io) ML server, providing a solution for detecting and handling spaghetti incidents during
your prints.

> This repository is a fork of
> [nberktumer/ha-bambu-lab-p1-spaghetti-detection](https://github.com/nberktumer/ha-bambu-lab-p1-spaghetti-detection)
> with security fixes, a built-in detection that replaces the blueprint, and a generated dashboard. See
> [What this fork changes](#what-this-fork-changes). The installation links below install from this fork.

How to support this fork and the original project is described under [Support](#support).

## Features

- **Spaghetti Detection:** Utilize Obico's machine learning server to identify and prevent spaghetti issues.
- **Critical/Standard Notifications:** Stay informed with customizable notifications.
- **Warn/Pause/Cancel Print on Failure Detection:** Take proactive measures by automatically warning, pausing or canceling print jobs upon the detection of spaghetti-related failures, preventing wasted material and time.
- **Third Party Camera Support:** Any camera entity can also be used for detecting failures.

## What this fork changes

The original project is a blueprint, an integration that only forwards pictures to the ML server, and an add-on that runs
the ML server from a prebuilt image. This fork changes the following. The ML model, Darknet and the support for the
printers are unchanged, they are Obico's and Bambu Lab's.

**Security fixes**
- The add-on never passed its secret on to the ML server, so the server accepted every request. The secret is now
  enforced. A missing secret, or the old public default `obico_api_secret`, makes the server refuse all requests instead
  of accepting everyone.
- Secrets are compared in constant time. The server only fetches `http` and `https` pictures of at most 20 MB, and runs
  as an unprivileged user.
- The add-on and the standalone container are built from this repository. Darknet is compiled from a pinned commit and
  the model weights are checked against committed SHA-256 sums, instead of using unpinned prebuilt images.
- Flask, requests and gunicorn are updated, and the unused ipdb, redis and newrelic are removed.
- The GitHub workflows run with read-only permissions.

**The detection is built into the integration** (version 2.0.0, replaces the blueprint)
- It is set up under **Configure** on the integration. The address and secret of the ML server are tested when you save,
  and a wrong IP address or secret is pointed out right away.
- Notifications (standard or critical, with the picture and buttons), pausing or stopping the printer, and a second
  camera are settings, not parts of a blueprint. A camera that fails is skipped while the other works.
- It only runs while a print is running, and nothing wakes up while the printer is idle.
- A status sensor says what the detection is doing and why when it is not working.
- The values are remembered over a restart of Home Assistant. The calculation is the blueprint's, and a test compares
  it with the values the blueprint gave.

**A generated dashboard**
- A dashboard in the sidebar with the camera, print progress, temperatures, the AMS and filament, and the detection,
  found from the entities your printer has. The action *Generate printer dashboard* gives an editable copy.

**Other fixes**
- The entity ID of the last notify time entity had the wrong domain, which Home Assistant 2027.5 would stop accepting.
- The `predict` action encodes the picture address properly, has a timeout and tells you when the secret is rejected.

**Tests**
- A test suite in `tests/` runs against Home Assistant core. It covers the scoring, the settings, the detection, the
  dashboard and finding an old blueprint automation.

Breaking changes and how to move over are in [release_notes.md](release_notes.md) and *Moving from the blueprint*
below.

## Supported Printers
| Device          | Compatibility | 
|-----------------|---------------|
| X1 Series       | ✔️          
| P1 Series       | ✔️            
| A1 Series       | ✔️             


## Prerequisites

Ensure the following prerequisites are met before installing the Spaghetti Detection Integration:

- [Bambu Lab Integration](https://github.com/greghesp/ha-bambulab) must be installed.
- A server with at least 4GB of RAM that meets the [Obico hardware requirements](https://www.obico.io/docs/server-guides/hardware-requirements/).

<br>

> **_NOTE:_** The integration does **not** support the following devices:

| Device | Compatibility | 
| ---- | ----- |
| Raspberry Pi (Any Model) | ❌
| Home Assistant Green | ❌
| Home Assistant Yellow | ❌
| Latte Panda | ❌
| Jetson Nano 2gb | ❌

## Setup

Follow these steps to set up the Spaghetti Detection Integration:

1. **Install Obico ML Server**
    - Choose between installing it as a Home Assistant Addon or as a standalone Docker container.

2. **Install `Bambu Lab P1 - Spaghetti Detection` Home Assistant Integration**
3. **Set up the detection** in the settings of the integration
4. **Add the printer dashboard** (optional, it is added by the integration)

For detailed installation instructions and troubleshooting tips, refer to
the [Installation Guide](#link-to-installation-guide).

## 1. Install Obico ML Server

### Install Obico ML Server as Home Assistant Addon

To install Obico ML server as a Home Assistant Add-on you have 2 options:

1. Click the **Add Add-On Repository** button below, click **Add → Close** (You might need to enter the **internal
   IP address** of your Home Assistant instance first).

[![Open your Home Assistant instance and show the add add-on repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https://github.com/mvso/ha-bambu-lab-p1-spaghetti-detection)

2. Add the repository URL under **Settings → Add-ons → ADD-ON STORE** and click **⋮ → Repositories**:

       https://github.com/mvso/ha-bambu-lab-p1-spaghetti-detection

After adding the repository, install the add-on. The image is built on your Home Assistant machine from the sources in
this repository, so the first installation takes several minutes.

Then open the add-on **Configuration** tab and enter a secret of your own in `obico_api_secret` before starting it. There is
no default secret, and the old value `obico_api_secret` is rejected. A good secret can be generated with
`openssl rand -hex 32`.

### Install Obico ML Server as a Standalone Docker Container

The standalone container is built from the same sources as the add-on.

1. Clone this repository and build the image:

       git clone https://github.com/mvso/ha-bambu-lab-p1-spaghetti-detection
       cd ha-bambu-lab-p1-spaghetti-detection
       docker build -t ha_bambu_lab_p1_spaghetti_detection:local addon

2. Create the container with a secret of your own (`openssl rand -hex 32` generates one):

       docker create \
         --restart unless-stopped \
         --security-opt no-new-privileges:true \
         --env ML_API_TOKEN=<your own secret> \
         --publish 3333:3333 \
         --name ha_bambu_lab_p1_spaghetti_detection \
         ha_bambu_lab_p1_spaghetti_detection:local

3. Start the container using the following command:

       docker start ha_bambu_lab_p1_spaghetti_detection

### Install Obico ML Server as a Standalone Docker Container with Docker Compose

1. Clone this repository:

       git clone https://github.com/mvso/ha-bambu-lab-p1-spaghetti-detection
       cd ha-bambu-lab-p1-spaghetti-detection

2. Build and start the container with a secret of your own:

       ML_API_TOKEN=<your own secret> docker compose up -d --build

### Security notes

- The ML server rejects every detection request until a secret of your own is configured.
- Keep port `3333` on your local network. The server fetches the image URL it is given, and the secret travels over
  plain HTTP, so it must not be reachable from the internet.
- The image URL sent to the ML server and included in notifications contains Home Assistant's short-lived camera access
  token.

## 2. Install Home Assistant Integration

### HACS

1. Click the button below to download and install the integration:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mvso&repository=ha-bambu-lab-p1-spaghetti-detection&category=Integration)

2. Go to **Settings → Devices & services → Add Integration** and add **Bambu Lab P1 - Spaghetti Detection** integration.

### Manual

Manually copy the contents of the custom_components folder to your Home Assistant config/custom_components folder. After
restarting Home Assistant, add and configure the integration through the native integration setup.

## 3. Set Up the Detection

The detection is done by the integration itself and is set up in its own settings. It is turned off until you turn it
on.

1. Go to **Settings → Devices & services → Bambu Lab P1 - Spaghetti Detection** and click **Configure**. If the
   integration is not there yet, add it first with **Add integration**.
2. Fill in the settings below and turn on **Run the detection**.
3. Save. The address and secret of the ML server are tested, so a wrong IP address or secret is pointed out right away.

| Setting | Description |
| ---- | ----- |
| **Obico ML server address** | For example `http://192.168.1.50:3333`. |
| **Obico ML server secret** | The secret from the add-on or `ML_API_TOKEN`. The old default value is not accepted. |
| **Home Assistant address** | Optional. The address the ML server uses to fetch the picture. Empty means the internal address of Home Assistant. |
| **Camera** / **Second camera** | The camera of the printer, or any camera that sees the print. The second one is optional. Both are analysed and the highest score counts. If one fails, the other is still used. |
| **Print status sensor** | The *Print status* sensor of the printer. The detection runs while it is `running`. |
| **Current stage sensor** | The *Current stage* sensor of the printer. A new print starts when it becomes `printing`. |
| **Chamber light** | Optional. Turned on before each picture if it is off, when automatic light is on. |
| **Detection frequency** | Every 1, 5, 10, 30 or 60 seconds, while a print is running. Nothing runs while the printer is idle. Use a longer time with two cameras. |
| **Notification** | *Standard*, *Critical* (the phone sounds an alarm even when it is silent) or *None*. |
| **Notification service** | For example `notify.mobile_app_<your_phone>`. `notify.notify` reaches all mobile devices. The ones that exist are offered. |
| **On failure** | *Warn only* sends the notification. *Pause the print* and *Stop the print* also press the matching button. |
| **Pause / Resume / Stop button** | The buttons of the printer from the Bambu Lab integration. Pause and stop are needed for the failure actions. Resume and stop also give the notification its *Resume Printing* and *Stop Printing* buttons. |
| **Printer power switch** | Optional. The smart plug that powers the printer. It is shown with its history on the dashboard. |

**Newer printer firmware without Developer LAN Mode** does not let the Bambu Lab integration control the printer, and
the buttons are then missing. Leave them empty and keep **On failure** at *Warn only*. You still get the notification.

### How it works

While a print is running, a picture of each camera is sent to the ML server every few seconds. The scores are added to a
short and a long running average, and a failure is reported when the score has risen clearly above what the print has
looked like so far. A steady score, for example spaghetti that was there from the start, is not a rise. No verdict is
given before 30 pictures have been analysed in a print, which takes 2.5 minutes at 5 seconds. A failure is not reported
again within a minute.

The sensor **Spaghetti Detection - Status** says what the detection is doing: off, waiting for a print, collecting
pictures, monitoring or error. An error has its reason in the attribute `error`, a warning about an old blueprint
automation in `warning`, and what was done about the last failure in `last_failure`. The status is also on the
dashboard. The values of the calculation are number entities, and they are remembered over a restart of Home Assistant.

The notification picture is given as an address within Home Assistant, so the mobile app shows it both at home and away.
A failure is also sent as the event `bambu_lab_p1_spaghetti_detection_failure_detected` with the data `confidence` (0 to
1) and `camera`, which an automation of your own can use.

### Moving from the blueprint

The blueprint is no longer part of the integration. To move over:

1. Turn off, or delete, the automation made from the blueprint. The detection warns in its status if it is still on,
   as both would update the same values.
2. Fill in the settings above with the values you used in the blueprint. The old default secret `obico_api_secret` is
   not accepted by the server.

The blueprint's *Failure action* is **On failure**, *Mobile devices notification service* is **Notification service**,
and *Automatically turn on printer lights* is **Turn on the chamber light automatically**.

## 4. Printer Dashboard

The integration adds a dashboard called **3D printer** to the sidebar. There is nothing to configure: it finds the
entities of your Bambu Lab printer on its own, also when they have been renamed, and only shows what your printer
actually has.

- **Printer**: laid out in columns from left to right. First an overview picture of the printer camera with the job,
  status, progress, layer, temperatures, speed, AMS values and remaining time laid over it, then the camera, print
  progress, temperatures, printer status and the spaghetti detection values.
- **Filament**: every AMS with the colour, filament, type and remaining amount of each slot, the external spool and the
  AMS climate. This view is left out when the printer has neither.

Two of the cards come from optional settings of the integration (see above): **Printer power switch** adds a card with
the history of the smart plug, placed furthest to the left, and **Second camera** is used as the picture behind the
overview, with the printer's own camera when none is set. The camera below it is always the printer's own. Leave them
empty and the cards are left out.

The dashboard is rebuilt each time it is opened, so a new AMS or a second printer shows up after reloading the page. It
is read-only and uses English or Norwegian labels depending on the language of Home Assistant.

The values in the spaghetti detection card are maintained by the detection, so do not change them by hand.

### Making your own editable copy

If you want to change the dashboard, or it does not appear in the sidebar:

1. Go to **Developer tools → Actions**, select **Bambu Lab P1 - Spaghetti Detection: Generate printer dashboard** and
   click **Perform action**.

2. Copy the whole response.

3. Go to **Settings → Dashboards → Add dashboard → New dashboard from scratch** and open the new dashboard.

4. Click the pencil, then **⋮ → Raw configuration editor**, replace everything with the copied response and save.

Home Assistant has no official way for an integration to add a dashboard, so the automatic one relies on internals that
can change between Home Assistant releases. If that happens the integration keeps working and logs a warning, and the
action above still gives you the dashboard.

## Credits

- **Naim Berk Tümer ([@nberktumer](https://github.com/nberktumer))**: the original integration, blueprint and add-on
  that this fork started from: https://github.com/nberktumer/ha-bambu-lab-p1-spaghetti-detection
- **Greg Hesp ([@greghesp](https://github.com/greghesp))**: https://github.com/greghesp/ha-bambulab
- **Obico ([@TheSpaghettiDetective](https://github.com/TheSpaghettiDetective))**: https://github.com/TheSpaghettiDetective/obico-server


## Support

**This fork.** If you find the work in this fork useful, you can support it on Ko-fi. This supports the changes listed
under [What this fork changes](#what-this-fork-changes): the security fixes, the built-in detection, the dashboard and
the tests. It does not go to the original project.

[![Support me on Ko-fi](https://storage.ko-fi.com/cdn/kofi2.png?v=3)](https://ko-fi.com/by_mvso)

**The original project.** The integration, blueprint and add-on this fork started from are the work of Naim Berk Tümer
([@nberktumer](https://github.com/nberktumer)). You can support that work through
[nberk on Patreon](https://www.patreon.com/nberk/shop).

[![Support the original project on Patreon](https://img.shields.io/badge/Patreon-nberk-F96854?logo=patreon&logoColor=white)](https://www.patreon.com/nberk/shop)
