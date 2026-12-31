# Debug tools

All commands run from the project folder with Python 3.11. The emulator is a headless Ymir (no window, no sound output); set `YMIR_HEADLESS` and `YMIR_BIOS` if they are not in the usual place.

| Need | Command |
| --- | --- |
| Show one text record | `python tools/text.py show JSWAT03-012` |
| Which record is this line on screen? | `python tools/text.py find "got the rear"` |
| Compare original and rebuilt records | `python tools/text.py compare` |
| Width, line, glyph, cue-order and missing-text flags | `python tools/text.py flags` |
| Wrong terms, assumed gender, Japanese left | `python tools/glossary.py` |
| Check the whole built disc | `python tools/verify.py` |
| No-change rebuild test | `python tools/build.py --null` |
| Preview every English picture / the HUD | `python tools/images.py`, `python tools/hud.py` |
| Rebuild the title logo (movie, still, preview) | `python tools/title.py`, `--draw` for the preview only |
| Font simulator, and compare with the game | `python tools/preview.py`, `python tools/preview.py compare` |
| Film every text screen from cold boots (about ten minutes; or name the sessions) | `python tools/font_tour.py` |
| Find every page and label in those pictures, pixel by pixel | `python tools/font_check.py` (needs `tools/findmask.dll`: `gcc -O2 -shared -o tools/findmask.dll tools/findmask.c`) |
| Play movies and check their subtitles against the cue list | `python tools/check_movies.py JSWAT08` |
| Compare every radio subtitle with the simulator (about 3 minutes a mission; `--long` for multi-page clips only) | `python tools/check_radio.py 1 STATE`, STATE saved in a paused mission |
| Jump to a stage and its evaluation | `python tools/play_stage.py 2 95` |
| Labelled UI screenshots from `work/ui/ui_map.json` | `python tools/ui_map.py` |
| Coverage report | `python tools/coverage.py` |
| Drive the game by script | `python tools/emu.py IMAGE.cue --load STATE --sheet out.png "tap C 60" "shot name"` |
| Dump RAM, video memory; disassemble SH-2 | `tools/ramdump.py`, `tools/vdump.py`, `tools/sh2.py` |

The scripts of the 2026-12-31 playtest are kept with the working files, not in the repository (`work/playtests/J-SWAT-20261231-0934/scripts`, run from the run folder): `start.py` starts a mission from a cold boot, `play.py` walks and fights through a part of it, `between.py` steps through menus and movies, `boss.py` plays the last gun fight, `chain3.py` plays all of mission 3 up to both choices.

Emulator states are tied to one disc image: after a rebuild, start again from a fresh boot.

Useful addresses: vblank counter 0x0605DE5C; voice tick 0x06007718; voice channels 0x06049500 + n*0x41E8; mission text hooks at 0x0606EAC0; front-end hooks at 0x0607D000.
