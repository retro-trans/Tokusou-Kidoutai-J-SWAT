"""Count translated records by category and write docs/coverage.md.  coverage.py"""
import json, os
import engine, images, tr
R = engine.R; J = lambda n: tr.load(n[:-5])
S = J("script.json"); M = J("movies.json"); V = J("voice.json"); C = J("credits.json"); src = {r["id"]: r for r in json.load(open(R + "/work/source/text/script.jp.json", encoding="utf-8"))}
stale = [r["id"] for r in S if r["sha"] != src[r["id"]]["sha"]]; miss = sorted(set(src) - {r["id"] for r in S if r["en"]})
sub = [r for r in V if r.get("cues")]; quiet = [r for r in V if not r.get("cues")]; unclear = [r["id"] for r in quiet if "unclear" in json.dumps(r).lower()]
pics = {}
for n, f in images.files().items(): pics[n.split("/")[-1][3:] if "_rlz/" in n else n] = len(f.p)
T = ["# Translation coverage", "", "Written by `python tools/coverage.py`. This counts translation only; what was seen running is in [playtest.md](playtest.md).", "",
"| Category | Records | Done | Notes |", "| --- | --- | --- | --- |",
"| Briefing and evaluation text | %d | %d | %s |" % (len(src), len(src)-len(miss), "source fingerprints match" if not stale else "source changed: %s" % stale),
"| Movies with speech or text | %d movies, %d cues | all | timed subtitles |" % (len(M), sum(map(len, M.values()))),
"| Movies without anything to translate | 8 | reviewed | JSWAT02, 04, 06, 07, F02, E, L01, L02 (04 and 06 only have a shouted \"Go!\") |",
"| Voice clips | %d | %d subtitled, %d without words | %s |" % (len(V), len(sub), len(quiet), ("not understood: " + ", ".join(unclear)) if unclear else ""),
"| Pictures with Japanese text | %d | %d | %s |" % (sum(pics.values()), sum(pics.values()), ", ".join("%s %d" % x for x in sorted(pics.items()))),
"| Mission HUD | 8 planes | labels, 16 gun plates, 4 sights, compass | |",
"| Title logo | movie and still picture | all | `tools/title.py` |",
"| Staff roll | %d blocks | all | rebuilt as a new movie |" % len(C), "",
"## Left as they are", "",
"- **Voices** stay in Japanese, with subtitles.",
"- **One voice clip** (IVENT1/102): a very short cry that could not be made out. It has no subtitle.",
"- **Level textures** (`ST*.TEX`): all 131 reviewed at 4x. Nothing readable in Japanese; the red stamps on some crates are smudges.", "",
"## Uncertain", "",
"- The HUD words LIFE and HP replace two labels 5-6 pixels high that could not be read. They sit beside the energy counter, so they name what the counter shows.",
"- The shouts IVENT1-3/11 and 58 were made out by comparing several speech models; they are likely, not certain.",
"- Voice and movie lines were written down by ear (speech recognition, then corrected by context). There is no script to check them against.",
"- `Havan`, `Handgunner's`, `Yamate` and `Tsukada` are only heard, never seen written, so their spelling is ours.",
"- Name readings in the staff roll are best guesses; Japanese names can often be read more than one way."]
open(R + "/docs/coverage.md", "w", encoding="utf-8").write("\n".join(T) + "\n"); print("\n".join(T[6:14])); print("stale", stale, "missing", miss)
