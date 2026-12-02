# Pilota fine-tune italiano (LoRA) di OmniVoice. SMOKE TEST ESEGUITO (2026-12-02); pilot vero NON ancora eseguito.

Stato onesto: la pipeline completa e' stata verificata end-to-end su GPU gratuita (Colab T4) con uno
smoke test reale (30 step su 35 campioni). Il pilot vero (1000 step su ore di dati) NON e' ancora stato
eseguito: nessun modello utilizzabile e' stato prodotto.

Base upstream (verificata su github.com/k2-fsa/OmniVoice): docs/training.md, docs/lora_finetuning.md,
examples/run_finetune.sh (stadio 0 tokenizza con bosonai/higgs-audio-v2-tokenizer, stadio 1 accelerate launch omnivoice.cli.train),
config examples/config/train_config_finetune_lora.json. Il file qui e' una variante di quel config.

Differenze rispetto al config upstream LoRA (parzialmente validate dallo smoke):
steps 1000 (upstream 5000), batch_tokens 4096 e gradient_accumulation 2 (per memoria), max_batch_size 16,
mixed_precision fp16 invece di bf16 (la T4 non ha bf16 nativo; fp16 accettato dal trainer, verificato nello smoke), keep_last_n 3.

Dati: prep_cml_it.py usa CML-TTS italiano (ylacombe/cml-tts), Public Domain / CC-BY-4.0, non gated, 24 kHz,
~131 h train (73,78 M + 57,51 F secondo la scheda). Da attribuire: citare CML-TTS e LibriVox.
Voci reali di lettori volontari LibriVox: nessun clonaggio o imitazione di persone specifiche.

Smoke test 2026-12-02 (Colab T4, VRAM 15.360 MiB, RAM 12,7 GB). Eseguito davvero; numeri dall'output della cella:
1. prep_cml_it.py in streaming: 35 record train + 4 dev (441,1 s + 55,1 s di audio), 61 MB in data/cml_it.
2. Tokenizzazione: lo script upstream extract_audio_tokens va in OOM-kill su 12,7 GB di RAM perche'
   duplica torch + modello in piu' processi (ProcessPoolExecutor spawn, mp.Manager, DataLoader con
   loader_workers=24 di default). Il caricamento in-process misurato chiede solo ~1,6 GB di picco.
   tokenize_inproc.py riusa la stessa pipeline con executor e manager in-process e loader_workers=0:
   39 campioni tokenizzati in 32 s, senza OOM.
3. make_data_lst.py costruisce i manifest data.lst (tar audio + jsonl testo + num_items + secondi reali):
   train 35 shard / 35 items / 441,1 s; dev 4 shard / 4 items / 55,1 s.
4. Training LoRA smoke (r16 alpha32, lr 1e-4, 30 step, eval a 15, fp16, batch 1 x accum 2):
   30/30 step in 3 min 12 s (6,42 s/it medio). Loss train: primo step ~5,19 -> ultimo 3,83.
   Eval loss: 3,44 (step 15), 4,64 (step 30). Parametri allenabili 26.886.144 su 639.463.424 (4,20%).
   Checkpoint salvato in exp/smoke/checkpoint-30 (solo disco VM, non conservato).
   Nota: con 35 campioni la loss scende ma resta rumorosa; non e' un risultato di qualita',
   dimostra solo che la pipeline gira.

Non eseguito (resta da fare per il pilot):
1. prep su piu' ore di dati (--max_hours 20 o piu'): PARZIALMENTE FATTO, vedi aggiornamento sotto (2,0 h pronte).
2. training completo (1000 step) e ascolto A/B cieco su testi lunghi: BLOCCATO da quota GPU, vedi sotto.
3. eval_baseline.py prima/dopo.

Aggiornamento 2026-12-02 (pomeriggio, stato reale):
1. Prep dati pilot COMPLETATO su runtime CPU Colab: 529 esempi (515 train / 14 dev, dev_every 40),
   2,0 ore di audio, 305 MB, testo narrativo italiano multi-speaker (CML-TTS, verificato a mano sui JSONL).
   I dati vivono solo sul disco temporaneo della VM Colab: niente copie su Google Drive (decisione
   dell'utente, privacy). Rigenerabili da zero in ~2 minuti con prep_cml_it.py (streaming veloce).
2. BLOCCO GPU in corso: dalle 07:41 CET Colab risponde "Cannot connect to GPU backend - usage limits"
   (quota T4 gratuita esaurita dopo ~4 h di uso nella notte). 8 controlli orari 07:41-14:41 CET,
   sempre bloccato. Il training pilot (1000 step) e l'A/B partono appena la quota torna.
3. Riferimenti vocali per il pilot e l'A/B: i 3 campioni sintetici gia' generati dal modello base
   (voce automatica, maschile, femminile; NESSUNA voce di persone reali). Il training principale resta
   su dati reali CML-TTS; addestrare sulle uscite sintetiche del modello stesso resta un esperimento
   separato e misurato, perche' puo' degradare la qualita' (ciclo auto-referenziale).

Memoria e parametri misurati nello smoke: 639,5M parametri totali (log del trainer), LoRA addestra 26,9M (4,20%);
VRAM dentro i 15.360 MiB del T4 (solo warning non fatali del caching allocator); RAM ben sotto i 12,7 GB.
