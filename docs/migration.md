# Migrating from Home-Assistant-DreamScreen-Service

The old integration (domain `dreamscreen`, YAML, entity `dreamscreen.<name>`)
and this one use the same domain and the same UDP port. They cannot run side
by side on one Home Assistant instance. Test on a separate instance first,
then switch.

## Steps

1. Note every automation and script that uses `dreamscreen.*` actions or the
   `dreamscreen.<name>` entity (Settings → Entities → search, or
   *Related* on the entity).
2. Remove the `dreamscreen:` block from `configuration.yaml`.
3. Remove the old integration in HACS and delete
   `custom_components/dreamscreen` if it remains.
4. Install this integration, restart, set up the device.
5. Rewrite the actions with the table below, then test.

Rollback: remove this integration, reinstall the old one, restore the YAML.

## Action mapping

| Old action | New action |
| --- | --- |
| `dreamscreen.set_mode` `mode: 0` | `light.turn_off` on the light |
| `dreamscreen.set_mode` `mode: 1` | `light.turn_on` with `effect: video` (or `select.select_option` *Mode* → `video`) |
| `dreamscreen.set_mode` `mode: 2` | `light.turn_on` with `effect: music` |
| `dreamscreen.set_mode` `mode: 3` | `select.select_option` *Mode* → `ambient` |
| `dreamscreen.set_brightness` `brightness: 85` | `light.turn_on` with `brightness_pct: 85` |
| `dreamscreen.set_hdmi_source` `source: 0/1/2` | `select.select_option` *HDMI input* → the input's name |
| `dreamscreen.set_ambient_scene` `scene: n` | `light.turn_on` with the scene as `effect` (e.g. `fireside`) |
| `dreamscreen.set_ambient_color` `color: "#FFEDAA"` | `light.turn_on` with `rgb_color: [255, 237, 170]` |
| `dreamscreen.set_hdr_tone_remapping` | `switch.turn_on` / `switch.turn_off` *HDR tone remapping* |
| `dreamscreen.restart_device` | `button.press` *Restart* |

Old scene numbers: 0 random_color, 1 fireside, 2 twinkle, 3 ocean,
4 rainbow, 5 july_4th, 6 holiday, 7 pop, 8 enchanted_forest.

Old state attributes are separate entities now: `hdmi_input` → *HDMI input*
select, `hdmi_active_channels` → *HDMI n signal* binary sensors,
`ambient_scene` → *Ambient scene* select.
