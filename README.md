<p align="center"><img src="branding/logo.png" alt="LUNACADE logo" width="640"></p>

# LUNACADE

**An open-source, 3D-printable, clamshell handheld that plays Lua arcade games — made by people, with a little help from AI.**

LUNACADE (Lua + *luna*, the moon + arcade) is a cheap, fully open-source pocket console built around an ESP32-S3. It runs **LunaOS**, a small OS with a launcher, game store client, achievements and themes, and one Lua game at a time through a simple drawing/input/audio SDK. The same OS core runs on your PC as a simulator. An AI skill + MCP server let anyone describe a game and get a playable cart. You can sideload it over USB-C and publish it to the LUNACADE store. Every part can be bought on AliExpress or assembled by JLCPCB. The case prints on a home 3D printer.

- Master plan: [PLAN.md](PLAN.md)
- AI app-development skill (Cursor, Claude Code, Codex, etc.): [.agents/skills/lunacade-app-dev/SKILL.md](.agents/skills/lunacade-app-dev/SKILL.md) (and [AGENTS.md](AGENTS.md))
- Build journal (for the blog/video): [docs/journal/](docs/journal/)
- Branding: [branding/](branding/)
- Reference images: [docs/reference/](docs/reference/)

Status: **planning (Phase 0)**, Dec 2026. Decisions: name LUNACADE approved; v1 is a **folding clamshell with two screens** (top = game, bottom = launcher/controls, optional touch). License (proposed): hardware CERN-OHL-S-2.0, software MIT, docs/art CC BY-SA 4.0.

## Repository Layout

- `os/` — LunaOS: portable C core (`os/luna_core/`), desktop simulator (`os/simulator/`), ESP32-S3 firmware (`os/esp32s3/`) and the system Lua launcher (`os/lua/system/launcher.lua`). See [os/README.md](os/README.md).
- `games/` — the Lua games, side by side with `os/`: `luna_obby/`, `luna_doom/`, `lunar_drifter/` (each with a `main.lua`).
- `hardware/` — KiCad schematics/PCB, BOM and SPICE simulations.
- `enclosure/` — 3D-printable clamshell enclosure.
- `docs/` — build journal and documentation.
