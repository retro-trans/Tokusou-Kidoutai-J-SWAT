# Tokusou Kidoutai J-SWAT — translation project

An English translation of **Tokusou Kidoutai J-SWAT** (Sega Saturn, Banpresto, 1996), and the tools it is built with.
It supports the original Japanese release, **T-20602G V1.003**.

## Contribute

All the text found in the game is translated, but no human has proofread it or played it by hand yet.
To help with proofreading, playtesting or bug reports, on this project or the next one, please join the Discord:

**[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

Two things would help most: someone who understands spoken Japanese to check the subtitles, which were written down by ear, and a run on a
real Saturn. The parts that need a player are listed under [Status](#status).

## Play it

**[Download the current release](https://github.com/retro-trans/Tokusou-Kidoutai-J-SWAT/releases/latest)**. Version 0.8.0 covers:

- Briefings, evaluations and advice.
- 267 pictures with text: menus, equipment, tactics, news tickers and save screens.
- Subtitles for 157 movie lines, 322 radio calls in the missions and the commander's three verdicts. The voices stay in Japanese.
- The mission HUD, the title logo and the staff roll.

It also fixes a freeze in mission 3 that the Japanese disc has in the emulator too.

### Apply

You need your own disc image, split into one `.bin` per track (12 tracks) with a `.cue`. Only tracks 1 and 2 change.

1. In [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest), open **Automatic**, click **Refresh catalog**, then
   **Browse** to the `.cue` of your original disc. All 12 tracks must be beside it.
2. Choose **Latest** and a new output folder, then click **Patch**.
3. Open the `.cue` in the new folder. It holds the complete English disc.

Tracks 3 to 12 and the `.cue` must have the names below, `Tokuso Kidoutai J-SWAT (Japan) (Track 03).bin` and so on. If your `.cue` is
missing or different, use the one in `J-SWAT-CUE-v0.8.0.zip` from the release.

| Platform | Edition | Required input | Patch |
| --- | --- | --- | --- |
| Sega Saturn | Japan (T-20602G V1.003) | Track 1 `.bin`, 743,232 bytes | `J-SWAT-English-v0.8.0-Track01.xdelta` |
| Sega Saturn | Japan (T-20602G V1.003) | Track 2 `.bin`, 406,987,728 bytes | `J-SWAT-English-v0.8.0-Track02.xdelta` |

To patch by hand, use Delta Patcher, or xdelta3 in PowerShell with the patches beside your disc files:

```powershell
New-Item -ItemType Directory English
xdelta3 -d -s "Tokuso Kidoutai J-SWAT (Japan) (Track 01).bin" J-SWAT-English-v0.8.0-Track01.xdelta "English\Tokuso Kidoutai J-SWAT (Japan) (Track 01).bin"
xdelta3 -d -s "Tokuso Kidoutai J-SWAT (Japan) (Track 02).bin" J-SWAT-English-v0.8.0-Track02.xdelta "English\Tokuso Kidoutai J-SWAT (Japan) (Track 02).bin"
```

Then copy the `.cue` and tracks 3 to 12 into the `English` folder.

| | SHA-1 before | SHA-1 after 0.8.0 |
| --- | --- | --- |
| Track 1 | `894e75217efee64184af6a027699640867839e88` | `b39b7ede67a380888ad045652fe860de88554de9` |
| Track 2 | `418302cb2f0fa9681487b2481a87e3e533e1be2c` | `0ae2d0b248465b264fcbc8b746e4d5aa934e1b0f` |

**Start the patched game from a cold boot.** Emulator save states from the Japanese disc keep the old program in memory. Saves made with the
Japanese version have not been tested, so back up your console memory first.

## Check the translation

The English is in [work/translation/en/](work/translation/en). With your own disc extracted (the first commands [below](#translate-it)),
these show a line with its place in the game, and the Japanese for the briefing and evaluation texts:

```sh
python tools/text.py show B11              # one record
python tools/text.py find "got the rear"   # which record is this line on screen?
```

The movies and radio calls have no Japanese script on the disc. To check those, listen to the game.

## Translate it

To fix a line, or to take the game into another language, edit the `.en.json` files in [work/translation/en/](work/translation/en). They
hold IDs, times and English. The font covers plain ASCII only, so other alphabets need work in [tools/vwf.py](tools/vwf.py).

Put your `Tokuso Kidoutai J-SWAT (Japan)` `.bin` files and `.cue` in this folder, then:

```sh
gcc -O2 -shared -o tools/lzss.dll tools/lzss.c   # once: the packer
python tools/extract_files.py                    # unpack the disc into work/source
python tools/extract_text.py                     # export the Japanese text of your disc
python tools/credits.py                          # make the English staff roll movie
python tools/title.py                            # make the English title logo
#   ... edit work/translation/en/*.en.json ...
python tools/text.py flags                       # lines that are too long or too fast
python tools/build.py                            # build work/output/J-SWAT-EN-v0.8.0
python tools/verify.py                           # compare the built disc with the original and the plan
python tools/make_patch.py                       # make and test the patches (needs xdelta3)
```

Without changes to the text, this gives exactly the checksums above. Your disc files are only read, never changed.

## What is here

| Path | Contents |
| --- | --- |
| [work/translation/en/](work/translation/en) | the English translation |
| [work/glossary/](work/glossary) | names and terms |
| [work/ui/](work/ui) | labelled screenshots and coordinates of the interface |
| [tools/](tools) | extraction, build, checking, patch and playtest tools |
| [docs/debug_tools.md](docs/debug_tools.md) | every tool, and useful memory addresses |
| [docs/formats.md](docs/formats.md) | how the disc, text, pictures and movies are stored |
| [docs/vwf.md](docs/vwf.md) | the font, and how the text on screen is checked |
| [docs/coverage.md](docs/coverage.md) | what is translated, and what is uncertain |
| [docs/playtest.md](docs/playtest.md) | what has been seen running |
| [docs/hardware_notes.md](docs/hardware_notes.md) | changes that could matter on a real Saturn |
| [BASE_RULES.md](BASE_RULES.md) | general rules for a project like this |
| [CHANGELOG.md](CHANGELOG.md) | every version and what changed |
| [LICENSE.md](LICENSE.md) | what you may do with the tools and the translation |

## Using these tools

You need Python 3.11, `ffmpeg` and `gcc`:

```sh
pip install numpy pillow fonttools capstone
```

`make_patch.py` needs xdelta3 on the path or in the variable `XDELTA3`. The tools were only run on Windows. The playtest tools
(`emu.py`, `font_tour.py`, `check_radio.py` and others) also need a headless build of the Ymir emulator, set with `YMIR_HEADLESS` and
`YMIR_BIOS`. You do not need them to build.

## Do not sell this

This translation is free. Do not sell it, and do not sell anything made with it: no pre-patched discs or images, no loaded memory
cartridges or consoles, no paywalled downloads.

You are welcome to fork it, fix it, or translate it into another language, for noncommercial use and with credit. The tools are under
[PolyForm Noncommercial 1.0.0](LICENSE-TOOLS.md). The English text, docs and patches are under [CC BY-NC 4.0](LICENSE-TEXT.txt).
[LICENSE.md](LICENSE.md) says what each one covers.

It is an unofficial fan translation of a game that belongs to its owners, including Banpresto. This repository has no disc image and no
Japanese script. You need your own copy of the game.

## Credits

| Role | |
| --- | --- |
| Project lead | pow |

Translation, tools and reverse engineering were done with Claude (Anthropic), directed by pow. The translation is machine-produced
and then edited by machine passes.

The font is [Fusion Pixel Font](https://github.com/TakWolf/fusion-pixel-font) by TakWolf, under the SIL Open Font License 1.1
([license](tools/font/OFL.txt)).

## Status

| | |
| --- | --- |
| Translation | all text found in the game. One very short cry could not be made out and has no subtitle |
| Human proofreading | not started. The text has only had machine passes |
| Playtesting | by script, in the Ymir emulator only |

**Played in English:** a script played all three missions to their end, with both endings of mission 3, on versions 0.1.2 to 0.1.4. It used
cheats for energy, ammunition and weaker enemies. 0.1.5 changed only fonts and pictures. Its text screens were compared with a font simulator,
but the missions were not played again. 0.8.0 is the same disc as 0.1.5, byte for byte.

**Not played yet:** side rooms the script had no reason to enter, a mission cleared without cheats or by arresting everybody, and anything on
a real Saturn.

**Uncertain:** movie and radio lines were written down by speech recognition and corrected by context. Some names, such as Havan and several in
the staff roll, are best guesses. [docs/coverage.md](docs/coverage.md) lists them.

[CHANGELOG.md](CHANGELOG.md) lists every version.
