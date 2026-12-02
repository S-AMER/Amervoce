# Test

Stato: NON ESEGUITI. Questi file sono materiale di test preparato, non risultati.

- `test_suite_it.txt`: frasi di prova (numeri, percentuali, nomi di marchi, luoghi) per controllare pronuncia e coerenza di voce.
- `test_lungo.txt`: testo lungo per controllare la stabilità della voce su più frasi.
- `run_suite.sh`: genera ogni riga come file separato e un file unico, usando `omnivoice_italiano.py` (script da riga di comando, la GPU non è mai stata testata con questo script; i campioni sono stati prodotti con `../amervoce.py` su Colab). Mai eseguito.

Cosa è stato eseguito davvero: solo i tre campioni in `../samples/` (testo `../samples/testo_prova.txt`), su Colab T4 gratuita. Coerenza del timbro, seed fisso e testo lungo non sono stati verificati.
