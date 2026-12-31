"""Record inspector.
 text.py show ID           one record: source, English, place in the game files, layout width (B11, JSWAT03-012, IVENT1/26, IROIRO/BAD)
 text.py find "words"      which record a line seen on screen comes from
 text.py compare           original against rebuilt records in the built disc (briefing and evaluation tables)
 text.py flags             all records that break a rule: width, lines, glyphs, cue order, missing translation"""
import glob, json, os, sys
import tr, vwf, engine
R = engine.R; D = engine.TR; J = lambda n: tr.load(n[:-5])
def source():
    """the Japanese briefing and evaluation text, read from your own disc by extract_text.py"""
    p = R + "/work/source/text/script.jp.json"; return {r["id"]: r["jp"] for r in json.load(open(p, encoding="utf-8"))} if os.path.exists(p) else {}
def records():
    jp = source()
    for r in J("script.json"): yield r["id"], dict(kind="briefing/evaluation", where="IROIRO/%s -> %s @8000" % ("BRIF.RLZ" if r["file"][0] == "B" else "LASTTBL.RLZ", r["file"]), jp=r.get("jp") or jp.get(r["id"], ""), en="\n".join(r["en"]))
    for k, c in J("movies.json").items():
        for r in c: yield r["id"], dict(kind="movie subtitle", where="FILM/%s.CPK %.1f-%.1f s; text in 1.BIN and the mission block of 2.BIN" % (k, r["start"], r["end"]), jp=r.get("jp", ""), en=r["en"])
    for r in J("voice.json"): yield r["id"], dict(kind="voice clip", where=r["id"] + (" ".join([""] + ["%.1fs" % t for t, _ in r.get("cues") or []])), jp=r.get("jp", ""), en="\n".join(s for _, s in r.get("cues") or []), status=r.get("status"))
def flags():
    n = 0
    def f(i, s): nonlocal n; n += 1; print(i, s)
    for r in J("script.json"):
        for p in r["en"]:
            try: vwf.wrap(vwf.clean(p), "talk", 272)
            except ValueError as e: f(r["id"], e)
        if not r["en"]: f(r["id"], "no translation")
    for k, c in J("movies.json").items():
        last = 0
        for r in c:
            try: engine.movie_lines(r)
            except ValueError as e: f(r["id"], e)
            if r["start"] < last or r["end"] <= r["start"]: f(r["id"], "cue order")
            if len(r["en"])/(r["end"]-r["start"]) > 24: f(r["id"], "fast: %.0f characters a second" % (len(r["en"])/(r["end"]-r["start"])))
            last = r["end"]
    for r in J("voice.json"):
        if not r.get("cues") and not r.get("status"): f(r["id"], "no subtitle and no reason given")
        if r.get("cues"):
            try: engine.voice_pages(r)
            except ValueError as e: f(r["id"], e)
    print(n, "flags")
def compare():
    import tempfile; from satdisc import Disc; import rlz, extract_text as X, inspect
    new = {}; d = Disc(glob.glob(R + "/work/output/J-SWAT-EN-v" + open(R + "/tools/VERSION").read().strip() + "/*(Track 01).bin")[0].replace("01).bin", "%02d).bin")); fs = {f[0]: f for f in d.files()}
    for a in ("BRIF.RLZ", "LASTTBL.RLZ"):
        b = d.read(fs["IROIRO/" + a]) if hasattr(d, "read") else b"".join(d.data(fs["IROIRO/" + a][1]+i) for i in range((fs["IROIRO/" + a][2]+2047)//2048))[:fs["IROIRO/" + a][2]]
        for k, (o, c, s, nm) in enumerate(rlz.entries(b)):
            if nm.endswith("IVENT.TBL"): new[nm] = rlz.unlz(b[o+20:], s)[0]
    import build; J_ = {r["file"]: r for r in J("script.json")}; bad = 0
    for a, k, nm, t in X.tables():
        n = new[nm]; m = X.message(n); want = build.talk(J_[nm]); ok = m == want and n[:0x8000] == t[:0x8000] and len(n) == len(t); bad += not ok
        print("%-14s %4d -> %4d bytes, %2d lines, other data %s  %s" % (nm, len(X.message(t)), len(m), m.count(b"\n")+1, "same" if n[:0x8000] == t[:0x8000] else "CHANGED", "ok" if ok else "MISMATCH"))
    print("%d records differ from what was meant" % bad); return bad
if __name__ == "__main__":
    a = sys.argv[1:] or ["flags"]
    if a[0] == "flags": flags()
    elif a[0] == "compare": sys.exit(compare() > 0)
    else:
        q = " ".join(a[1:]).lower()
        for i, r in records():
            if (a[0] == "show" and i.lower() == q) or (a[0] == "find" and q in r["en"].replace("\n", " ").lower()): print("[%s]" % i, *("%s: %s" % (k, v) for k, v in r.items() if v), sep="\n  ")
