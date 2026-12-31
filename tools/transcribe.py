"""Transcribe every distinct voice clip and movie with faster-whisper (Japanese draft, reviewed by hand afterwards).
Output: work/source/voice/asr.json {sha1: {files, dur, segs[[start,end,text,avg_logprob,no_speech]]}}. Resumable."""
import glob, hashlib, json, os, subprocess, sys
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = R + "/work/source/files/"; O = R + "/work/source/voice/"
os.makedirs(O, exist_ok=True)
def pcm(f):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(b, "f4")
if __name__ == "__main__":
    import ctypes, site
    for d in site.getsitepackages() + [site.getusersitepackages()]:
        for x in sorted(glob.glob(d + "/nvidia/*/bin/*.dll")):
            try: ctypes.CDLL(x)
            except OSError: pass
    from faster_whisper import WhisperModel
    J = O + "asr.json"; db = json.load(open(J, encoding="utf-8")) if os.path.exists(J) else {}
    groups = {}
    for f in sorted(glob.glob(F + "FILM/*.*")) + sorted(glob.glob(F + "*/*.AIF")):
        groups.setdefault(hashlib.sha1(open(f, "rb").read()).hexdigest()[:12], []).append(f.replace("\\", "/")[len(F):])
    m = WhisperModel("large-v3", device="cuda", compute_type="int8_float16")
    for h, fs in groups.items():
        if h in db: db[h]["files"] = fs; continue
        a = pcm(F + fs[0])
        if len(a) < 1600: db[h] = dict(files=fs, dur=len(a)/16000, segs=[]); continue
        a = a / max(0.05, float(np.abs(a).max())) * 0.9
        segs, _ = m.transcribe(np.pad(a, 4000), language="ja", beam_size=5, condition_on_previous_text=False, word_timestamps=True,
                               vad_filter=len(a) > 16000*20)
        db[h] = dict(files=fs, dur=round(len(a)/16000, 2), segs=[[round(s.start-.25, 2), round(s.end-.25, 2), s.text, round(s.avg_logprob, 2), round(s.no_speech_prob, 2)] for s in segs])
        json.dump(db, open(J, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(fs[0], db[h]["dur"], len(db[h]["segs"]), flush=True)
