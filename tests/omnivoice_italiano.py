#!/usr/bin/env python3
"""Narrazione italiana con OmniVoice base (k2-fsa/OmniVoice), locale o Colab con GPU.
API presa dal README ufficiale (OmniVoice.from_pretrained / model.generate). Esecuzione GPU NON testata.

Installazione (una volta):
  pip install torch==2.8.0 torchaudio==2.8.0   # su Colab e' gia' installato
  pip install omnivoice soundfile
Uso:
  python omnivoice_italiano.py testo.txt out.wav                      # voce automatica
  python omnivoice_italiano.py testo.txt out.wav --instruct "male"    # voice design (addestrato su zh/en, puo' essere instabile in italiano)
  python omnivoice_italiano.py testo.txt out.wav --ref mia_voce.wav --ref-text "trascrizione"  # solo voce propria o con consenso
"""
import argparse, re
import numpy as np, soundfile as sf, torch
from omnivoice import OmniVoice

ap = argparse.ArgumentParser()
ap.add_argument("text_file"); ap.add_argument("out")
ap.add_argument("--instruct"); ap.add_argument("--ref"); ap.add_argument("--ref-text")
ap.add_argument("--speed", type=float, default=1.0)
ap.add_argument("--steps", type=int, default=32)
a = ap.parse_args()

dev = "cuda:0" if torch.cuda.is_available() else ("mps" if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available() else "cpu")
dtype = torch.float16 if dev != "cpu" else torch.float32
model = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=dev, dtype=dtype)

text = open(a.text_file, encoding="utf-8").read().strip()
chunks, cur = [], ""
for s in re.split(r"(?<=[.!?])\s+", text):
    if cur and len(cur) + len(s) > 400:
        chunks.append(cur); cur = ""
    cur += (" " if cur else "") + s
if cur: chunks.append(cur)

kw = dict(language="it", speed=a.speed, num_step=a.steps)
if a.ref: kw.update(ref_audio=a.ref, **({"ref_text": a.ref_text} if a.ref_text else {}))
elif a.instruct: kw.update(instruct=a.instruct)

pause = np.zeros(int(24000 * 0.25), dtype=np.float32)
wav = []
for i, c in enumerate(chunks, 1):
    audio = model.generate(text=c, **kw)   # lista di np.ndarray a 24 kHz
    wav += [np.asarray(audio[0], dtype=np.float32), pause]
    print(f"{i}/{len(chunks)} ok")
sf.write(a.out, np.concatenate(wav), 24000)
print("scritto", a.out)
