# Playtest coverage: 0.8.0

0.8.0 is the same disc as 0.1.5, byte for byte, so everything said about 0.1.5 below holds for it.

Tested in a headless Ymir build with the sound off. **Not tested on a real Saturn.** On 2026-12-31 a script played all three missions to their real end, with the energy and ammunition topped up and enemies made weak: missions 1 and 2 on 0.1.2, mission 3 on 0.1.3 and 0.1.4 with both endings. One mission was lost on purpose without cheats. The full report and its screenshots are kept with the working files, not in the repository.

0.1.5 changes fonts and pictures only. No mission was played through again on it: `tools/font_tour.py` filmed its text screens from cold boots (missions, scores and advice set in RAM), and `tools/font_check.py` compared them with the simulator.

Rows marked 0.1.0 or 0.1.1 are older tests of parts that have not changed since.

| Part | Seen | How |
| --- | --- | --- |
| Boot, opening text, title movie, still title, menu | yes | fresh boot, 0.1.5 |
| Briefings of missions 1-3 | every page, with all three target times | 0.1.5 |
| Equipment (automatic and by hand), tactics | yes | mission 1 |
| Weapon data sheets | all 15, with their ammunition page and scrolling line | 0.1.1, stepped through by script |
| Missions 1-3, HUD, pause | start to end, one route through each | script with cheats; mission starts of 1 and 3 set in RAM |
| Losing a mission | defeat, evaluation, same mission again | no cheats. The game has no retry question |
| RESCUED and ARRESTED tags | RESCUED on 0.1.5; ARRESTED on 0.1.1, only partly in view | autopilot, mission 1 |
| Radio subtitles | all 322 clips that have text; every clip longer than one page to its end | compared with the simulator pixel by pixel (`tools/check_radio.py`), 0.1.5 |
| Movie subtitles | all 157 cues over their own picture | 0.1.0; JSWAT05B repeated on 0.1.4, JSWAT10 on 0.1.5 |
| Commander's verdicts and ranks A-F | all six ranks, all three verdicts | forced endings, 0.1.1 |
| Advice texts | all 11 | the five for a failed mission were chosen by hand instead of at random |
| News tickers after missions 1 and 2 | both, to the end | forced endings, 0.1.0 |
| Rank menu, save, load, next mission | yes | 0.1.0; save after mission 1 loads into mission 2, as intended |
| Save messages | all five the game can load | shown by setting the state of the save check, not by really filling the memory |
| Ending and staff roll | both complete, back to the title | after playing mission 3 to its end, 0.1.3 |
| Options, key config, music player, colour control, exit | yes | |
| Movie player | every title; three movies played, stopped and left again | titles: unlocked in RAM, 0.1.1. Also opened after finishing the game, 0.1.3 |
| Font against the simulator | all 60 briefing, evaluation, advice and verdict pages and 11 pairs, every pixel equal; 261 of 302 picture labels found. The rest: 14 HUD gun names (two of 16 seen), texts the game never loads, and a few rare plates | `tools/font_check.py`, `tools/preview.py compare`, 0.1.5 |

## Not seen running

- Side rooms the script had no reason to enter, and radio lines that depend on them.
- A mission cleared without cheats, or by arresting everybody.
- The save messages with a memory that is really full or not initialised.

Loading a save made after mission 3 starts the game at mission 1. The original disc does the same.
