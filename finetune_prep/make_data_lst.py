"""Costruisce data/tok/{train,dev}/data.lst per il training OmniVoice.

Formato riga: <abs tar> <abs jsonl> <num_items> <num_seconds>.
I valori reali sono letti dagli shard prodotti dalla tokenizzazione:
num_items = righe nel jsonl dello shard; durata dal wav originale
(audio_path nel record, soundfile), fallback num_tokens/25 (25 fps
= 24000 Hz / hop 960 del tokenizer higgs-audio-v2).
"""
import glob
import json
import os

import soundfile as sf

for split in ["train", "dev"]:
    lines = []
    for jp in sorted(glob.glob(f"data/tok/{split}/txts/shard-*.jsonl")):
        idx = os.path.basename(jp).split("-")[-1].split(".")[0]
        tp = f"data/tok/{split}/audios/shard-{idx}.tar"
        assert os.path.exists(tp), tp
        n = 0
        sec = 0.0
        with open(jp) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                n += 1
                ap = r.get("audio_path")
                if ap and os.path.exists(ap):
                    sec += sf.info(ap).duration
                else:
                    sec += r.get("num_tokens", 0) / 25.0
        lines.append(f"{os.path.abspath(tp)} {os.path.abspath(jp)} {n} {sec:.3f}")
    mp = f"data/tok/{split}/data.lst"
    with open(mp, "w") as mf:
        mf.write("\n".join(lines) + "\n")
    tot_n = sum(int(l.split()[2]) for l in lines)
    tot_s = sum(float(l.split()[3]) for l in lines)
    print(f"{split}: {len(lines)} shards, {tot_n} items, {tot_s:.1f}s -> {mp}")
