# Translation coverage

Written by `python tools/coverage.py`. This counts translation only; what was seen running is in [playtest.md](playtest.md).

| Category | Records | Done | Notes |
| --- | --- | --- | --- |
| Briefing and evaluation text | 20 | 20 | source fingerprints match |
| Movies with speech or text | 7 movies, 157 cues | all | timed subtitles |
| Movies without anything to translate | 8 | reviewed | JSWAT02, 04, 06, 07, F02, E, L01, L02 (04 and 06 only have a shouted "Go!") |
| Voice clips | 400 | 331 subtitled, 69 without words | not understood: IVENT1/102 |
| Pictures with Japanese text | 267 | 267 | BRIF.1ST 22, BRIF.2ND 2, DATA.1ST 47, GAME.DAT 2, HYOUKA.DG2 1, LAST.1ST 27, LAST.2ND 30, LAST.3RD 7, OPEN.BG 2, OPTION.1ST 2, OPTION.2ND 57, SAVE01.DG2 1, SAVE02.DG2 1, SAVE03.DG2 1, SAVE04.DG2 1, SAVE05.DG2 1, SAVE06.DG2 1, SAVE07.DG2 1, SCROLL.DAT 61 |
| Mission HUD | 8 planes | labels, 16 gun plates, 4 sights, compass | |
| Title logo | movie and still picture | all | `tools/title.py` |
| Staff roll | 82 blocks | all | rebuilt as a new movie |

## Left as they are

- **Voices** stay in Japanese, with subtitles.
- **One voice clip** (IVENT1/102): a very short cry that could not be made out. It has no subtitle.
- **Level textures** (`ST*.TEX`): all 131 reviewed at 4x. Nothing readable in Japanese; the red stamps on some crates are smudges.

## Uncertain

- The HUD words LIFE and HP replace two labels 5-6 pixels high that could not be read. They sit beside the energy counter, so they name what the counter shows.
- The shouts IVENT1-3/11 and 58 were made out by comparing several speech models; they are likely, not certain.
- Voice and movie lines were written down by ear (speech recognition, then corrected by context). There is no script to check them against.
- `Havan`, `Handgunner's`, `Yamate` and `Tsukada` are only heard, never seen written, so their spelling is ours.
- Name readings in the staff roll are best guesses; Japanese names can often be read more than one way.
