# AGENTS.md

Guidance for anyone changing this repository, human or coding agent
(Codex, Claude Code, Copilot, ...). Keep it short and current.

## What this is

A Home Assistant custom integration for DreamScreen devices (domain
`dreamscreen`). All protocol work belongs in the library
[rvst1104/aiodreamscreen](https://github.com/rvst1104/aiodreamscreen); this
repository only maps it to Home Assistant. If you need a protocol change,
open a pull request there first, release it (it goes to PyPI automatically), then bump
`aiodreamscreen==X.Y.Z` in `manifest.json` and `pyproject.toml`.

Goal: meet the Home Assistant Integration Quality Scale up to Platinum, so the
integration could later be offered publicly or to Home Assistant Core. Track
the status in `custom_components/dreamscreen/quality_scale.yaml`.

## Layout

| Path | Purpose |
| --- | --- |
| `custom_components/dreamscreen/__init__.py` | Setup, unload, background discovery schedule |
| `transport.py` | Owner of the single UDP socket (port 8888) |
| `discovery.py` | Broadcast discovery → `integration_discovery` flows |
| `config_flow.py` | User, manual, discovery and reconfigure steps |
| `coordinator.py` | Polling every 30 s plus pushed updates |
| `entity.py` | Base entity, device info, error translation decorator |
| `light.py`, `select.py`, `switch.py`, `number.py`, `binary_sensor.py`, `button.py` | Platforms |
| `strings.json` | Source strings (English); copy to `translations/en.json`, translate `de.json` |
| `tests/fake.py` | In-process fake transport simulating a 4K |

## Commands

```bash
uv sync                                  # dev environment (Python 3.14)
uv run pytest                            # tests, coverage must stay ≥ 95 %
uv run pytest --snapshot-update          # after intended entity changes; review the diff
uv run ruff check . && uv run ruff format --check .
uv run mypy
```

CI additionally runs `hassfest` and the HACS validation.

## Rules

- Follow current Home Assistant core conventions: `probatio` (not
  voluptuous) for schemas, `ConfigEntry.runtime_data`, translated entity
  names (`_attr_translation_key`), translated exceptions, `has_entity_name`.
- No custom actions; expose features as entities.
- Every user-facing string goes into `strings.json` and both translation files.
- New entity: description in the platform module, translation, icon in
  `icons.json`, test in `tests/test_entities.py`, refresh snapshots.
- Never send firmware, bootloader, factory reset or Wi-Fi commands.
- Keep `quality_scale.yaml`, `README.md` and `CHANGELOG.md` current with
  every user-visible change.
- Conventional commits, one topic per branch (`feat/...`, `fix/...`).

## Parallel work

Several agents may work at the same time. Claim an issue before starting,
work on your own branch, rebase on `main` before the pull request, never
force-push `main`. Changes to `strings.json` or snapshots conflict easily:
keep them in small, separate commits.

## Releasing

Bump `version` in `manifest.json`, update `CHANGELOG.md`, merge to `main`,
then create a GitHub release `vX.Y.Z` (HACS shows releases as versions).
