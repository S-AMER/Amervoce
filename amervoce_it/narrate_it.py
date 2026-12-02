"""NON ESEGUITO SU GPU. Pipeline di narrazione italiana su OmniVoice (API upstream README):
normalizza -> suddivide in blocchi -> genera ogni blocco con LO STESSO prompt vocale
(voice_clone_prompt, stessa voce e stesso riferimento per tutto il testo, per coerenza)
-> concatena con pause reali.
Uso: python narrate_it.py --text testo.txt --ref ref.wav --ref_text "trascrizione" --out out.wav
Il riferimento deve essere una voce di cui si ha il diritto d'uso (propria o con permesso).
"""
import argparse
from normalize_it import normalize
from chunk_it import plan_chunks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--ref_text", default=None)
    ap.add_argument("--out", default="out.wav")
    ap.add_argument("--model", default="k2-fsa/OmniVoice")
    ap.add_argument("--num_step", type=int, default=32)
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--dry_run", action="store_true", help="solo normalizzazione+chunk, senza modello")
    a = ap.parse_args()
    text = normalize(open(a.text, encoding="utf-8").read())
    chunks = plan_chunks(text)
    if a.dry_run:
        for t, p in chunks:
            print(f"[{p:.2f}s] {t}")
        return
    import numpy as np
    import soundfile as sf
    import torch
    from omnivoice import OmniVoice
    model = OmniVoice.from_pretrained(a.model, device_map="cuda:0", dtype=torch.float16)
    prompt = model.create_voice_clone_prompt(ref_audio=a.ref, ref_text=a.ref_text)
    sr, parts = 24000, []
    for i, (t, pause) in enumerate(chunks):
        torch.manual_seed(a.seed + i)
        wav = model.generate(text=t, voice_clone_prompt=prompt, language="it",
                             num_step=a.num_step, speed=a.speed)[0]
        parts.append(np.asarray(wav, dtype=np.float32))
        if pause > 0:
            parts.append(np.zeros(int(sr * pause), dtype=np.float32))
    sf.write(a.out, np.concatenate(parts), sr)


if __name__ == "__main__":
    main()
