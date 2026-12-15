"""Generate narration segments with Kokoro and write timing json + full wav."""
import json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

VOICE, SPEED, SR = "af_heart", 0.92, 24000
# (id, text, pause_after_seconds)
LINES = [
    ("s1", "On cold days, something quiet happens in your mind.", 0.6),
    ("s2", "In one study, people kept a diary for thirty days. On the colder days, they felt more nostalgic.", 0.5),
    ("s3", "Put people in a cold room, and the same thing happened.", 0.7),
    ("s4", "Then the researchers flipped it. When people recalled a nostalgic memory, the room felt warmer to them.", 0.5),
    ("s5", "Nostalgia even helped them handle the cold itself.", 0.7),
    ("s6", "The researchers think nostalgia works like an inner thermostat. Memories, keeping you warm.", 0.9),
    ("s7", "It works on loneliness, too.", 0.5),
    ("s8", "In a 2008 study, the loneliest people felt the least supported. But they were also the most nostalgic.", 0.4),
    ("s9", "And that nostalgia made them feel more supported.", 0.8),
    ("s10", "That's why, when you feel alone, your mind drifts back to the people who loved you.", 0.5),
    ("s11", "Not to hurt you. To hold you.", 0.9),
    ("s12", "So the next time a memory warms you on a cold night, let it. It's doing its job.", 0.0),
]
LEAD = 0.5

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
