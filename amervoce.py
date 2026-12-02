"""Amervoce: narrazione italiana con OmniVoice base (k2-fsa/OmniVoice).
Testato su Colab T4 il 2026-12-01 (generate con language="it"). Seed e riuso voce: da verificare.
"""
import re, time, subprocess, numpy as np, soundfile as sf, torch
from omnivoice import OmniVoice

_model = None
def load():
    global _model
    if _model is None:
        dev = "cuda:0" if torch.cuda.is_available() else "cpu"
        _model = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=dev,
                                           dtype=torch.float16 if dev != "cpu" else torch.float32)
    return _model

def split_text(text, maxlen=400):
    out, cur = [], ""
    for s in re.split(r"(?<=[.!?])\s+", text.strip()):
        if cur and len(cur) + len(s) > maxlen:
            out.append(cur); cur = ""
        cur += (" " if cur else "") + s
    if cur: out.append(cur)
    return out

def narrate(text, out="out.wav", instruct=None, seed=None, speed=1.0, ref_audio=None, ref_text=None, pause=0.25):
    """seed: se dato, rifissa il seed prima di ogni frase (prova per timbro costante).
    ref_audio: solo voce propria o con consenso scritto."""
    m = load(); parts = []; gap = np.zeros(int(24000 * pause), dtype=np.float32)
    kw = dict(language="it", speed=speed)
    if ref_audio: kw.update(ref_audio=ref_audio, **({"ref_text": ref_text} if ref_text else {}))
    elif instruct: kw.update(instruct=instruct)
    for c in split_text(text):
        if seed is not None: torch.manual_seed(seed); np.random.seed(seed)
        a = m.generate(text=c, **kw)
        parts += [np.asarray(a[0], dtype=np.float32), gap]
    w = np.concatenate(parts); sf.write(out, w, 24000)
    return out, len(w) / 24000

def to_mp3(wav, mp3, bitrate="64k"):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-b:a", bitrate, mp3], check=True)
