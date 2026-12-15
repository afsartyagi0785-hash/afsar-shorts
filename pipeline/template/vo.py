"""Generate narration segments with Kokoro and write timing json + full wav."""
import json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

VOICE, SPEED, SR = "af_heart", 1.0, 24000
# (id, text, pause_after_seconds)
LINES = [
    ("s1", "Scientists showed heartbroken people a photo of their ex.", 0.3),
    ("s2", "Their brains lit up in areas that also respond to painful heat on the skin.", 0.45),
    ("s3", "Heartbreak doesn't just feel like pain. To your brain, it partly is.", 0.6),
    ("s4", "So why can't you let go?", 0.4),
    ("s5", "When scientists scanned people who were dumped but still in love, their reward and craving systems fired.", 0.25),
    ("s6", "The same circuits involved in cocaine addiction.", 0.4),
    ("s7", "That's why you check their profile at 2 a.m.", 0.6),
    ("s8", "So what actually helps?", 0.35),
    ("s9", "In one study, focusing on an ex's flaws made people feel less in love.", 0.3),
    ("s10", "Distraction lifted their mood, but didn't touch the love.", 0.6),
    ("s11", "Healing isn't one decision. It's a thousand small ones.", 0.6),
    ("s12", "If it hurts, you're not being dramatic. You're wired to connect.", 0.0),
]
LEAD = 0.25

k = Kokoro("tts/kokoro-v1.0.onnx", "tts/voices-v1.0.bin")
out, timings, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
for sid, text, pause in LINES:
    s, sr = k.create(text, voice=VOICE, speed=SPEED, lang="en-us")
    s = np.asarray(s, np.float32)
    # trim leading/trailing near-silence
    idx = np.where(np.abs(s) > 0.01)[0]
    s = s[max(0, idx[0] - 240): idx[-1] + 1200]
    dur = len(s) / SR
    timings.append({"id": sid, "text": text, "start": round(t, 3), "end": round(t + dur, 3)})
    out += [s, np.zeros(int(pause * SR), np.float32)]
    t += dur + pause
vo = np.concatenate(out)
vo = vo / np.max(np.abs(vo)) * 0.89
sf.write("vo.wav", vo, SR)
json.dump(timings, open("timings.json", "w"), indent=1)
print("total", round(len(vo) / SR, 2))
for x in timings: print(x["id"], x["start"], x["end"])
