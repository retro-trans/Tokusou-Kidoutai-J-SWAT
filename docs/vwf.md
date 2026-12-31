# Fonts and text rendering

Everything the patch writes is **Fusion Pixel 12px proportional** (latin, by TakWolf, SIL OFL 1.1, `tools/font/OFL.txt`). It is a bitmap font, so it is only used at whole multiples of its native size.

| Use | Form |
| --- | --- |
| Movie and radio subtitles, staff roll | native, 12 rows (`sub`) |
| Briefing, evaluation and verdict text | native, in the 16 rows of the game's text (`talk`), baseline under row 12 |
| Menu, equipment, tactics and save-screen labels, news tickers, HUD gun names | native |
| Mode plates, gun names on the data sheet, movie titles, "Load", EQUIPPED, SERVICING, RESCUED, ARRESTED | native, double strike: every letter drawn twice, one pixel apart, because the Japanese lettering there was heavy |
| PLAY and STOP; EXIT | three times native size; EXIT also double strike |

Three places cannot take the font as it is:

- The tiny HUD labels (WEAPON, TIMER, HEADING, ...) are 5 pixels high and keep hand-drawn capitals (`tools/hud.py`). The font needs 9.
- The compass letters sit in a row of 8 pixels, so one row of each letter is left out.
- The two gold lines of the title logo are double-struck Fusion Pixel capitals, stretched to the size of the logo. The big letters J-SWAT are drawn artwork.

`tools/vwf.py` turns the font into 1-bpp glyphs for 0x20-0x7E with a width table (width includes 1 px of space). The build writes that data after `1.BIN` and `2.BIN`. `tools/images.py` stops with an error if a label does not fit; it never squeezes one.

- Briefing box: 272 px wide, two lines a page. `vwf.paginate` ends pages at sentences, then commas, and evens out the line lengths. In this box it takes one more page rather than break inside a phrase.
- Commander's verdicts: the same box and font while the clip plays; when the clip ends the game's own advice text takes over.
- The game draws the 288-pixel box sprite 289 pixels wide, so screen column 160 repeats column 159. The simulator does the same.
- Movie subtitles: 304 px, up to two lines, in the black bar under the picture (y 198-223). The movie frame counter drives them, so they follow pauses and vanish on skip.
- Radio subtitles: black box x 80-235, y 196-219 on the helmet picture (NBG1), two lines of 150 px. The voice driver starts them; they stay 0.75 s after the clip, at least 1.5 s.

## Simulator and check in the game

Run all of these after every change to a font.

1. `python tools/preview.py` draws native-size boxes from the converted glyphs (longest, shortest, punctuation, every briefing and evaluation page) into `work/ui/preview`. `python tools/images.py` and `python tools/hud.py` do the same for the pictures and the HUD.
2. `python tools/font_tour.py` starts the built disc from a cold boot in several headless sessions and films every text screen (about ten minutes).
3. `python tools/font_check.py` looks for every simulated page and every label in those pictures, pixel by pixel, and lists what differs or was not seen (`work/ui/font_check.json`).
4. `python tools/preview.py compare` saves simulator and game side by side in `work/ui/pairs`; `python tools/check_radio.py 1 n_g1` (and 2, 3) compares every radio subtitle; add `--part 0/2` and `--part 1/2` to split it over two processes.
