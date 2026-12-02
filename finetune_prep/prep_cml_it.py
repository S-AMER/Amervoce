"""NON ESEGUITO. Prepara il manifest JSONL per il fine-tuning di OmniVoice
dal sottoinsieme italiano di CML-TTS (ylacombe/cml-tts, config "italian").
Licenza dataset: Public Domain / CC-BY-4.0 (attribuzione richiesta). Non richiede account.
Formato di output = quello di upstream examples/run_finetune.sh:
{"id","audio_path","text","language_id"}.
Uso: python prep_cml_it.py --out data/cml_it --max_hours 20 --min_lev 0.9
"""
import argparse, io, json, os
import soundfile as sf
from datasets import Audio, load_dataset

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="data/cml_it")
ap.add_argument("--max_hours", type=float, default=20.0)
ap.add_argument("--min_lev", type=float, default=0.9)  # similarita' testo/ASR (campo levenshtein)
ap.add_argument("--dev_every", type=int, default=100)   # 1 esempio su N va in dev
a = ap.parse_args()

os.makedirs(f"{a.out}/wav", exist_ok=True)
ds = load_dataset("ylacombe/cml-tts", "italian", split="train", streaming=True)
ds = ds.cast_column("audio", Audio(decode=False))  # evita torchcodec: decodifica con soundfile
f_tr = open(f"{a.out}/train.jsonl", "w", encoding="utf-8")
f_dv = open(f"{a.out}/dev.jsonl", "w", encoding="utf-8")
secs, n = 0.0, 0
for ex in ds:
    if ex.get("levenshtein") is not None and ex["levenshtein"] < a.min_lev:
        continue
    uid = f"cml_it_{n:07d}_spk{ex['speaker_id']}"
    path = f"{a.out}/wav/{uid}.wav"
    arr, sr = sf.read(io.BytesIO(ex["audio"]["bytes"]))
    sf.write(path, arr, sr)
    rec = {"id": uid, "audio_path": os.path.abspath(path),
           "text": ex["text"], "language_id": "it"}
    (f_dv if n % a.dev_every == 0 else f_tr).write(json.dumps(rec, ensure_ascii=False) + "\n")
    secs += ex["duration"]; n += 1
    if secs / 3600 >= a.max_hours:
        break
print(f"{n} esempi, {secs/3600:.1f} ore")
