# Amervoce-it: ingegneria italiana per narrazione (testata su CPU e su GPU T4)

IMPLEMENTATO E TESTATO (CPU, solo libreria standard, `python -m unittest discover -s tests`; 12 test passati anche nel runtime Colab):
- normalize_it.py: numeri, ordinali, date, ore, euro, percentuali, unita', gradi, abbreviazioni, romani, "un/una/un'",
  email, URL, numeri di telefono.
- chunk_it.py: suddivisione di testi lunghi con pause (paragrafo/riga/puntini/frase/virgola), protezione abbreviazioni.
- tests/test_it.py: test unitari. Verificano le regole, NON la qualita' audio.

ESEGUITO SU GPU (Colab, Tesla T4, 1 dicembre 2026):
- bench_step1.py: benchmark WER su 3 testi x 3 modi (grezzo/normalizzato/pipeline). Risultati in RESULTS_step1.md:
  la normalizzazione migliora il WER medio da 0.168 a 0.131; picco VRAM 4.48 GB.
- narrate_it.py: pipeline completa con stesso voice_clone_prompt per tutti i blocchi e pause reali, eseguita nel
  benchmark (modo "pipeline"). La coerenza della voce tra blocchi non ha ancora una metrica oggettiva.

NON FATTO: nessun training completato. Vedi ../finetune_prep per la preparazione LoRA; smoke test di 30 step su T4
in corso, nessun risultato di training da riportare finche' non termina.

Limiti noti: euristiche (genere di "1 ...", maschili in -a, orari con punto solo dopo "alle"); niente sigle e accenti
tonici; numeri romani solo dopo parole chiave; il taglio a meta' di un importo visto nel benchmark e' stato corretto
in chunk_it.py (test di regressione incluso), da rieseguire su GPU (vedi RESULTS_step1.md). Upstream OmniVoice offre anche normalize_text=True (num2words per interi),
da confrontare in A/B.
