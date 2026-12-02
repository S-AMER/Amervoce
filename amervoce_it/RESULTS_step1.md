# Amervoce — risultati passo 1 (GPU)

Data: 1 dicembre 2026. Ambiente: Google Colab gratuito, GPU Tesla T4 (15360 MiB), notebook `amervoce_step1.ipynb`.

## Eseguito davvero su GPU

- 12 test unitari della normalizzazione italiana: tutti passati nel runtime Colab.
- Benchmark su 3 testi (numeri, lungo, dialogo) x 3 modi (grezzo, normalizzato, pipeline completa con chunking), voce automatica dal primo blocco.

## Metriche

WER con Whisper-small contro riferimento normalizzato:

| testo | grezzo | normalizzato | pipeline |
|---|---|---|---|
| numeri | 0.431 | 0.353 | 0.412 |
| lungo | 0.073 | 0.040 | 0.048 |
| dialogo | 0.000 | 0.000 | 0.000 |
| media | 0.168 | 0.131 | 0.153 |

Attenzione: il WER su "numeri" e' gonfiato perche' Whisper trascrive le cifre in numeri mentre il riferimento le espande in lettere; i miglioramenti qualitativi della normalizzazione (Sig. -> signor, 22° -> ventiduesimo, 12,50 euro -> dodici euro e 50 centesimi) sono confermati dalle trascrizioni HYP stampate.

- VRAM: picco 2.86 GB in single-shot, 4.48 GB con pipeline (chunk multipli).
- Velocita' di generazione: circa 0.2-0.4x realtime su T4.

## Bug noti

- Il chunking ha tagliato a meta' l'importo "...dodici euro e cinquanta | centesimi...". CORRETTO in `chunk_it.py` (taglio sicuro: un blocco non finisce piu' su congiunzioni, preposizioni, numeri o "euro/virgola"; regressione coperta da test_amount_not_split, 13 test passati su CPU). Da rieseguire su GPU per confermare l'effetto sull'audio.

## Implementato ma non ancora misurato

- Coerenza della voce tra i chunk (nessuna metrica oggettiva ancora).
- Fine-tuning LoRA dell'italiano: preparazione dati da CML-TTS e smoke test di 30 step su T4 in corso; nessun risultato di training da riportare finche' non e' eseguito.
