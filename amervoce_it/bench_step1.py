"""GPU step 1: confronto su testi lunghi italiani.
A) raw: testo grezzo intero a OmniVoice; B) norm: testo normalizzato intero; C) pipeline: normalizza + blocchi + voce coerente.
Metriche: WER (Whisper small, vs testo normalizzato atteso), durata audio, tempo di generazione, VRAM di picco.
Ipotesi da verificare, non risultati noti."""
import re, time, json, torch, numpy as np, soundfile as sf, jiwer
from transformers import pipeline
from omnivoice import OmniVoice
from normalize_it import normalize
from chunk_it import plan_chunks

TEXTS = {
 "numeri": "Il 1 dicembre 2026 alle 18:30 il Sig. Rossi ha pagato 12,50 € per 3,5 km di strada. Nel 2025 erano 1.250 persone, oggi il 15% in più. Il 22° piano dista 21 km, circa 2 ore e 15 minuti di viaggio.",
 "lungo": ("Varese è una città lombarda che si affaccia sull'omonimo lago, a pochi chilometri dal confine svizzero. "
  "Chi arriva in treno trova subito il centro storico, con le sue piazze, i caffè e le botteghe artigiane. "
  "Nel pomeriggio, quando la luce cala sul Sacro Monte, la città sembra rallentare. I turisti salgono lungo la via delle cappelle, "
  "mentre i residenti tornano a casa dal lavoro.\n\nIl giorno dopo, il 15 marzo 2025, il Dott. Bianchi ha raccontato la storia del quartiere: "
  "nel secolo XIX c'erano appena 3.500 abitanti, ora sono più di 80.000. Ha parlato per quasi 2 ore, senza dimenticare nessuno, "
  "dagli artigiani agli studenti, fino alle famiglie arrivate da lontano per costruire qui il proprio futuro. "
  "Alla fine, tutti hanno applaudito a lungo."),
 "dialogo": "«Dove vai così di fretta?» chiese Marta. «Al mercato», rispose lui, «ho solo 20 minuti!» Lei sorrise, poi disse piano: «Allora portami una pesca, ma una sola, perché ne ho già mangiate troppe». Il cielo, intanto, si faceva sempre più scuro.",
}
dev = "cuda:0"
model = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=dev, dtype=torch.float16)
asr = pipeline("automatic-speech-recognition", model="openai/whisper-small", device=0, torch_dtype=torch.float16)
SR = 24000
norm_words = lambda s: re.sub(r"[^\w\s]", "", s.lower()).split()

def gen(text, prompt=None):
    kw = dict(text=text, language="it", num_step=32)
    if prompt is not None:
        kw["voice_clone_prompt"] = prompt
    return np.asarray(model.generate(**kw)[0], dtype=np.float32)

def pipeline_audio(text, seed=0):
    chunks = plan_chunks(normalize(text))
    parts, prompt = [], None
    for i, (t, p) in enumerate(chunks):
        torch.manual_seed(seed + i)
        w = gen(t, prompt)
        if prompt is None:
            sf.write("self_ref.wav", w, SR)
            prompt = model.create_voice_clone_prompt(ref_audio="self_ref.wav", ref_text=t)
        parts.append(w)
        if p > 0:
            parts.append(np.zeros(int(SR * p), dtype=np.float32))
    return np.concatenate(parts), len(chunks)

def wer_of(wav, target):
    sf.write("tmp.wav", wav, SR)
    hyp = asr("tmp.wav", generate_kwargs={"language": "it"}, chunk_length_s=30)["text"]
    return jiwer.wer(" ".join(norm_words(target)), " ".join(norm_words(hyp))), hyp

rows = []
gen("Prova di riscaldamento.")
for name, raw in TEXTS.items():
    target = normalize(raw)
    for mode in ("raw", "norm", "pipeline"):
        torch.cuda.reset_peak_memory_stats(); t0 = time.time()
        if mode == "raw": wav, n = gen(raw), 1
        elif mode == "norm": wav, n = gen(target), 1
        else: wav, n = pipeline_audio(raw)
        el = time.time() - t0
        w, hyp = wer_of(wav, target)
        rows.append(dict(text=name, mode=mode, chunks=n, audio_s=round(len(wav)/SR, 1), gen_s=round(el, 1),
                         wer=round(w, 3), vram_gb=round(torch.cuda.max_memory_allocated()/1e9, 2)))
        print(rows[-1], flush=True); print("HYP:", hyp, flush=True)
        sf.write(f"out_{name}_{mode}.wav", wav, SR)
print(json.dumps(rows))
for m in ("raw", "norm", "pipeline"):
    r = [x["wer"] for x in rows if x["mode"] == m]
    print(m, "WER medio", round(sum(r)/len(r), 3))
