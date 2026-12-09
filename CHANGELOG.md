# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.4] - 2026-12-09

### Fixed

- Requires aiodreamscreen 0.2.2, which spaces commands to the device. On a
  real 4K, switching from ambient to video (brightness and mode in one
  action) left the LEDs on the ambient color while the device reported video.
- The light sets the mode or effect first and the brightness after it.

### Changed

- README: discovery of the first device happens under *Add integration*;
  background discovery runs once a device is set up.

## [0.2.3] - 2026-12-09

### Added

- Brand images (icon and logo, light and dark) shown in Home Assistant 2026.3+.

### Fixed

- The light no longer shows the stored ambient color in video, music or scene
  mode, where it made the light look lit in that color.

## [0.2.2] - 2026-12-09

### Changed

- The library aiodreamscreen is now installed from PyPI (`aiodreamscreen==0.2.1`)
  instead of a GitHub release URL.

## [0.2.1] - 2026-12-09

### Changed

- Push updates: a real 4K reports changes (remote, app, HDMI signal) on its
  own, so the integration is now `local_push` and polls only every 60 s as a
  safety net (was 30 s).

## [0.2.0] - 2026-12-09

Tested on a real DreamScreen 4K.

### Changed

- The select formerly called *Music source* showed the music visualizer
  style; it is now **Music visualizer** (styles 1-4). A new **Music source**
  select switches between HDMI audio and the audio jack.
- **Color boost** is now a select with the four levels of the device
  (off, low, medium, high) instead of a switch.
- Requires aiodreamscreen 0.2.0.

### Upgrade note

The old `select.<name>_music_source` (key `music_mode_type`) and
`switch.<name>_color_boost` entities are no longer provided. Delete them
under Settings → Entities if they remain as unavailable.

## [0.1.0] - 2026-12-09

### Added

- UI setup with broadcast discovery, manual entry and reconfiguration.
- Background discovery after start and every 15 minutes; updates changed IP
  addresses of configured devices.
- Light with brightness, ambient color and effects (video, music, 9 scenes).
- Selects for mode, HDMI input, ambient scene and music source.
- Switches for HDR tone remapping, color boost, letterbox/pillarbox
  detection, CEC, USB power, indicator light and HDMI hot plug detection.
- Numbers for video frame delay, fade rate, minimum luminosity and
  saturation.
- HDMI signal binary sensors, restart button, diagnostics.
- English and German translations.
