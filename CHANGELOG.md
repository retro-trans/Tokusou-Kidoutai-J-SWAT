# Changelog

## 0.8.0 - 2026-12-31

First public release. The disc is the same as 0.1.5, byte for byte; only the version number and the names of the patch files changed.

- Patches are now named `J-SWAT-English-v0.8.0-Track01.xdelta` and `-Track02.xdelta`.
- Retro Trans can patch the whole disc folder in one step.

## 0.1.5 - 2026-12-31

One font everywhere. Not released.

- All English text now uses Fusion Pixel 12px at whole multiples of its own size. Exceptions: the gold lines of the title logo are stretched, and the tiny 5-pixel HUD capitals stay hand-drawn because the font needs 9. It replaces Roboto Condensed in the briefing and evaluation text, menus, equipment and tactics screens, news tickers, save screens, HUD gun names and the gold lines of the title logo. Movie and radio subtitles and the staff roll already used it. Heavy plates use the same letters struck twice.
- The label beside the bullet on the ammunition page now says "Load" instead of "AMMO", which no longer fits.
- Fixed: bits of the Japanese lettering on the flip board and the NOT IN USE label of the key config, and on the PLAY button of the movie player.
- Fixed: single stray pixels under the gun names in the mission HUD.
- Labels that do not fit now stop the build; they used to be squeezed.
- `check_radio.py` notices when the running mission plays a call of its own over the tested clip and shows the clip again. It can also run in parts.
- Tools: a fresh clone builds the same disc from the committed English files alone.
- Tools: `font_tour.py` films every text screen of the build, `font_check.py` compares them with the font simulator.

## 0.1.4 - 2026-12-31

Result of the first playthrough of all three missions. Not released. 0.1.2 and 0.1.3 were test builds on the way here and were never handed over.

- Fixed (B03): mission 3 could freeze for good on the second floor, in the scene at the hidden door. The Japanese disc freezes at the same place in the emulator.
- Fixed (B04): two subtitles were missing in the ending where the last leader is arrested.
- Fixed (B05): the red computer text in the ending movie now has a subtitle (157 movie cues in all).
- Fixed (B01): the lit labels of the key config had a patch of the wrong background.
- Fixed (B02): the label on the flip board of the key config was cut off at the top and bottom.
- Tools: `text.py`, `verify.py`, `check_radio.py` and `check_movies.py` now always look at the version named in `tools/VERSION`; with several builds in `work/output` they used to take the oldest.

## 0.1.1 - 2026-12-31

Fills the gaps left in 0.1.0. Not released.

- Title logo in English, both the animated movie and the still picture behind the menu.
- HUD labels beside the energy counter now read LIFE and HP.
- Six short shouts in the missions have subtitles now (322 clips in all).
- Fixed: specks of the old lettering on the movie titles in the options.
- Fixed: ends of "Length" and "Caliber" showing past the labels on the ammunition page.
- All 131 level textures checked; nothing to translate.

## 0.1.0 - 2026-12-31

First complete English build. Not released.

- All briefing and evaluation text in English, with a proportional font.
- Timed English subtitles for the movies (156 cues), the radio voices in the missions (316 clips) and the commander's spoken verdicts. The voices stay in Japanese.
- 267 pictures with Japanese text redrawn: menus, equipment, tactics, weapon data, news tickers, opening text, save screens.
- Mission HUD in English: weapon plates, sight labels, timers, compass.
- Staff roll rebuilt in English.
- Not translated: the animated title logo, and three HUD labels that are too small to read. See `docs/coverage.md`.
