# DreamScreen for Home Assistant

Local control of **DreamScreen 4K, HD and Solo** (and basic SideKick support)
in Home Assistant. Set up from the UI, found automatically, no cloud, no YAML.

A modern replacement for the archived
[Home-Assistant-DreamScreen-Service](https://github.com/J3n50m4t/Home-Assistant-DreamScreen-Service),
built along the
[Integration Quality Scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/)
(see [`quality_scale.yaml`](custom_components/dreamscreen/quality_scale.yaml)).
Protocol code lives in the separate library
[aiodreamscreen](https://github.com/rvst1104/aiodreamscreen).

> **Status: alpha.** Not yet verified on every model. See
> [Known limitations](#known-limitations) and please report what works.

## Features

| Entity | What it does |
| --- | --- |
| **Light** (the device) | On = last mode, off = sleep, brightness, ambient RGB color; effects *Video*, *Music* and all 9 ambient scenes |
| Select **Mode** | Sleep, Video, Music, Ambient |
| Select **HDMI input** | Options carry the input names set in the DreamScreen app |
| Select **Ambient scene** | Random color, Fireside, Twinkle, Ocean, Rainbow, July 4th, Holiday, Pop, Enchanted forest |
| Selects (configuration) | Music visualizer (4 styles), music source (HDMI audio or audio jack), color boost (off/low/medium/high) |
| Switches (configuration) | HDR tone remapping, letterbox and pillarbox detection, CEC power control, CEC input switching, CEC passthrough, USB power, indicator light auto off, HDMI hot plug detection (disabled by default) |
| Numbers (configuration) | Video frame delay, fade rate, minimum luminosity, saturation red/green/blue (disabled by default) |
| Binary sensors (diagnostic) | Signal present on HDMI 1, 2 and 3 |
| Button | Restart |

Only entities the device actually reports are created, so a SideKick gets the
light, mode and scene, but no HDMI entities.

**Data updates:** the device reports changes on its own (mode, HDMI input,
HDMI signal and more, verified on a 4K), so Home Assistant shows them
immediately, also when you use the DreamScreen remote or app. Changes made
through Home Assistant show up at once. As a safety net the full state is
read every 60 seconds.

**Discovery:** *Add integration → DreamScreen* searches the network and lists
the devices it finds. Once one device is set up, Home Assistant also searches
after every start and every 15 minutes, offers further devices under
*Settings → Devices & services* and updates the address of a device whose IP
changed.

## Supported devices

| Model | Status |
| --- | --- |
| DreamScreen 4K | Primary target |
| DreamScreen HD, Solo | Same protocol as the 4K, expected to work |
| SideKick | Light, mode, scenes (state layout from real hardware by another project) |
| Connect | Not supported |

## Installation

### HACS (custom repository)

1. HACS / Marketplace → ⋮ → *Custom repositories* → add
   `https://github.com/rvst1104/ha-dreamscreen`, type *Integration*.
2. Install **DreamScreen**, then restart Home Assistant.

### Manual

Copy `custom_components/dreamscreen` into your `config/custom_components`
folder and restart Home Assistant.

Home Assistant installs the library [`aiodreamscreen`](https://pypi.org/project/aiodreamscreen/)
from PyPI on first start, so it needs internet access once.

## Setup

*Settings → Devices & services → Add integration → DreamScreen.* Pick a found
device or enter its address.

| Parameter | Description |
| --- | --- |
| Host | IP address or host name. A DHCP reservation is recommended; discovery corrects a changed address automatically. |

To change the address later: the integration's ⋮ menu → *Reconfigure*.

## Examples

```yaml
# Ambilight when the TV activity starts
- action: light.turn_on
  target:
    entity_id: light.living_room
  data:
    effect: video
    brightness_pct: 85

# Cozy scene in the evening
- action: light.turn_on
  target:
    entity_id: light.living_room
  data:
    effect: fireside

# Switch the HDMI input by the name you gave it in the DreamScreen app
- action: select.select_option
  target:
    entity_id: select.living_room_hdmi_input
  data:
    option: Apple TV
```

**Use cases:** follow the TV or AV receiver (video mode on, sleep off),
switch HDMI input together with your remote activity, run scenes as a mood
light, dim the backlight at night.

Migrating from the old integration? See [docs/migration.md](docs/migration.md).

## Known limitations

- DreamScreen devices answer to UDP port **8888** only. Home Assistant needs that
  port; no other program on the same host may use it (including the old
  DreamScreen integration).
- Home Assistant and the device must be in the same network segment for
  discovery (broadcast). Manual setup works across routers if UDP 8888 passes.
- HD/4K do not report whether ambient mode shows a color or a scene; the
  integration remembers what it set last. After a restart the light shows no
  effect while a scene that was started elsewhere is running.
- The HDMI input only switches if that input carries a signal (device behaviour).
- In video mode the device does not report whether the LEDs are lit. A source
  in standby that still sends a black picture keeps the light "on". Let an
  automation put the DreamScreen to sleep when the source or TV turns off.
- Some details are taken from the community protocol document and still need
  confirmation on real hardware, see
  [aiodreamscreen/docs/verification.md](https://github.com/rvst1104/aiodreamscreen/blob/main/docs/verification.md).

## Troubleshooting

- **Not found / "device does not answer":** check that UDP port 8888 is free
  on the Home Assistant host, that the device is powered and in the same
  network, then try manual setup with its IP address.
- **Command line check** from any PC in the same network:
  `uvx aiodreamscreen discover`
- **Debug logging:** integration page → *Enable debug logging*; every packet is
  logged by `aiodreamscreen`.
- **Diagnostics:** device page → *Download diagnostics* contains the full
  decoded state and the raw payload; attach it to issues.

## Removal

*Settings → Devices & services → DreamScreen → ⋮ → Delete*, then remove the
integration in HACS (or delete `custom_components/dreamscreen`) and restart.

## Development

See [AGENTS.md](AGENTS.md).

## License

MIT
