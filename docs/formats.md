# J-SWAT (Saturn, T-20602G V1.003): data formats

Source: 12-track BIN/CUE. Track 1 (mode 1, LBA 0-315) holds the file system and `0.BIN`; track 2 (mode 2 form 1/2, from LBA 316) holds everything else; tracks 3-12 are CD audio.
SHA-1 track 1 `894e75217efee64184af6a027699640867839e88`, track 2 `418302cb2f0fa9681487b2481a87e3e533e1be2c`.

| What | Where | Notes |
| --- | --- | --- |
| Main program | `0.BIN` | resident; loads the two overlays below at 0x06062000 |
| Front end (title, briefing, equipment, options, evaluation) | `1.BIN` | overlay at 0x06062000 |
| Mission engine | `2.BIN` + `JSWAT01-03.BIN` | overlay at 0x06062000, mission block at 0x06074000 |
| Archives | `IROIRO/*.RLZ` | list of entries {name, compressed size, size} each packed with an LZSS variant (`tools/rlz.py`) |
| Briefing and evaluation text | `BRIF.RLZ`, `LASTTBL.RLZ` -> `*IVENT.TBL` | 65536-byte tables; the message is at 0x8000: `00`, Shift-JIS text with `0A` line breaks, `01 01`. Two lines a page |
| Pictures | `PIX&PALET`, `PIX ONLY`, `PIX+` sheets, `.DG2` | records {mode, width, height, offset}; 4 bpp, 8 bpp or RGB555 (`tools/pix.py`). One picture is 32-bit (0x80 B G R): `OPEN.BG` 3, the still title shown after `JSTITLE.CPK` |
| Mission HUD | `GAME.RLZ/PANEL10.2D` | "SEGA SATURN SCR": 8 planes of 64x64 two-word pattern names and 3431 8x8 cells of 8 bpp (`tools/panel.py`, `tools/hud.py`) |
| Tickers | `DATA.RLZ/SCROLL.DAT`, `LAST.1ST`, `LAST.2ND` | 256x24 4-bpp strips shown one after the other |
| Movies | `FILM/*.CPK` | Sega FILM, Cinepak, 15 fps |
| Voices | `OTO/*`, `IROIRO/*`, `IVENT1-3/*` | AIFF and raw PCM |

There is no text in the executables apart from file names and debug strings (`tools/scan_sjis.py`). Everything else on screen is a picture or a movie.

## Values in work RAM

| Address | Meaning |
| --- | --- |
| 0x0602C0EC (byte) | mission number 1-3 |
| 0x0602C0F9 (byte) | movie chosen in the movie player, 0-11 |
| 0x0602C0C8 (long) | mission flags: 0x20 scene running, 0x40 next part, 0x100 failed, 0x200 cleared |
| 0x0602C0E9 (byte), 0x0602C0EE | floor, part of the mission |
| 0x0606CB20, 24, 28 (16.16), 0x0606CB30 | player position x, y, z and heading |
| 0x060391C4 + 168*n | people in the level |
| 0x0606CBD8 | scene number. 0x1B = last gun fight of mission 3, 0x1C-0x1E = its end |
| 0x0602CB18 + 128*n | the nine pillar guns: byte +1 is 4 when it can be hit and 6 when destroyed, word +72 is the hits left |
| 0x0603907A | rounds in the pistol |
| 0x0605B904, 0x0605B90C | SGL copies of the layer priorities: sprites, NBG1 (high byte) and NBG0 |
| 0x0602C102 (word) | energy; the HUD's COUNT |
| 0x0602C110 (3 words) | score |
| 0x0602C15A (word) | tries at this mission; 0-2, 3-4 and 5+ pick briefing Bn1, Bn2, Bn3 (target time) |
| 0x0602C150 (word) | 1 = movie player unlocked. Set by "Next Mission" after mission 3 |
| 0x06059FAE (word) | state of the save check at boot: 1 choose memory, 3 not initialised, 6 and 8 not enough space, 12 unusable record |

After a failed mission the game picks one of the five advice texts G-K at random (call at 0x0606D01C in `1.BIN`). Ranks A-F each have their own text. `SAVE03.DG2` and `SAVE05.DG2` are never loaded.
