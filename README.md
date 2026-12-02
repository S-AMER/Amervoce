# Amervoce

Prototipo di narrazione italiana basato su **OmniVoice** (k2-fsa), usato dalla base multilingue `k2-fsa/OmniVoice`.
**Non è un modello addestrato da noi.** Nessun fine-tuning: è un flusso di lavoro (script + notebook Colab) e tre campioni di prova.

## Stato (1 dicembre 2026)
- Provato su Colab gratuito con GPU T4: ~41 s di audio generati in ~12 s.
- Campioni in `samples/`: `amervoce_auto.mp3` (voce automatica), `amervoce_male.mp3`, `amervoce_female.mp3` (voice design con istruzione "male"/"female"). Testo: `samples/testo_prova.txt`.
- Controllo automatico con Whisper: testo quasi identico all'input. Possibili problemi di pronuncia su nomi inglesi (OpenAI, Anthropic, Claude) e su "Lugano", da verificare all'ascolto.
- Non verificato: coerenza del timbro tra frasi o tra video diversi. Il voice design è addestrato su cinese e inglese e in italiano può essere instabile.
- Nessuna clonazione di voci reali. Usare un audio di riferimento solo se è la propria voce o c'è consenso.

## Uso
Apri `amervoce.ipynb` in Colab (Runtime > GPU T4) ed esegui le celle, oppure:
```
pip install omnivoice soundfile
python -c "from amervoce import *; narrate('Ciao a tutti.', 'out.wav')"
```

## Crediti e licenze
- Modello e codice base: [k2-fsa/OmniVoice](https://github.com/k2-fsa/OmniVoice), Apache 2.0.
- Il codice originale di questo repository: nessuna licenza ancora scelta, quindi nessun permesso di riuso concesso finora (vedi `NOTICE`). Le parti di terzi restano con le loro licenze.
- I campioni sono audio generato da IA.
