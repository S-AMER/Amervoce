"""NON ESEGUITO. Valutazione baseline vs modello fine-tunato su testi italiani lunghi.
Genera audio per ogni riga di un file di testo e misura WER con un ASR (Whisper via transformers).
Uso: python eval_baseline.py --texts test_lungo.txt --out eval_base [--model k2-fsa/OmniVoice]
Pronuncia/consistenza: ascolto A/B cieco resta il giudizio finale; WER e' solo un indicatore.
"""
import argparse, os, re, json
import torch, soundfile as sf
from omnivoice import OmniVoice
from transformers import pipeline
import jiwer

ap = argparse.ArgumentParser()
ap.add_argument("--texts", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--model", default="k2-fsa/OmniVoice")
ap.add_argument("--asr", default="openai/whisper-small")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
tts = OmniVoice.from_pretrained(a.model, device_map="cuda", dtype=torch.float16)
asr = pipeline("automatic-speech-recognition", model=a.asr, device=0)
norm = lambda s: re.sub(r"[^\w\s]", "", s.lower()).split()
rows = []
for i, line in enumerate(l.strip() for l in open(a.texts, encoding="utf-8") if l.strip()):
    # API come nel repo Amervoce (amervoce.py): adattare se diversa.
    audio = tts.generate(text=line, language="it")[0]
    p = f"{a.out}/{i:03d}.wav"; sf.write(p, audio, 24000)
    hyp = asr(p, generate_kwargs={"language": "it"})["text"]
    rows.append({"i": i, "wer": jiwer.wer(" ".join(norm(line)), " ".join(norm(hyp)))})
json.dump(rows, open(f"{a.out}/wer.json", "w"))
print("WER medio:", sum(r["wer"] for r in rows) / max(1, len(rows)))
