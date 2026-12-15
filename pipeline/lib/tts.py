"""Kokoro narration -> vo.wav + timings.json. LINES = [(id, text, pause_after_s), ...]"""
import json, os, numpy as np, soundfile as sf

def make(lines, voice, speed=0.95, lead=0.5, tts_dir=None, sr=24000):
    from kokoro_onnx import Kokoro
    d = tts_dir or os.environ.get('TTS_DIR', '/home/claude/afsar-shorts/work/tts')
    k = Kokoro(f"{d}/kokoro-v1.0.onnx", f"{d}/voices-v1.0.bin")
    names = [v.split(':')[0] for v in voice.split('+')]
    lang = 'en-gb' if all(n.startswith('b') for n in names) else 'en-us'
    if '+' in voice:  # blend, e.g. "af_bella:0.55+af_nicole:0.45"
        voice = sum(float(v.split(':')[1]) * k.get_voice_style(v.split(':')[0]) for v in voice.split('+'))
    out, timings, t = [np.zeros(int(lead * sr), np.float32)], [], lead
    for sid, text, pause in lines:
        s, _ = k.create(text, voice=voice, speed=speed, lang=lang)
        s = np.asarray(s, np.float32)
        idx = np.where(np.abs(s) > 0.01)[0]
        s = s[max(0, idx[0] - 240): idx[-1] + 1200]
        dur = len(s) / sr
        timings.append({"id": sid, "text": text, "start": round(t, 3), "end": round(t + dur, 3)})
        out += [s, np.zeros(int(pause * sr), np.float32)]
        t += dur + pause
    vo = np.concatenate(out); vo = vo / np.max(np.abs(vo)) * 0.89
    sf.write("vo.wav", vo, sr); json.dump(timings, open("timings.json", "w"), indent=1)
    print("VO total", round(len(vo) / sr, 2), "s")
    for x in timings: print(x["id"], x["start"], x["end"])
    return timings
