#!/bin/bash
# Genera ogni riga del test come file separato e un file unico, per confrontare coerenza di voce e pronuncia.
# Uso: ./run_suite.sh  (richiede omnivoice_italiano.py e GPU o Space con quota)
mkdir -p suite; i=0
while IFS= read -r line; do i=$((i+1)); echo "$line" > suite/r$i.txt
  python omnivoice_italiano.py suite/r$i.txt suite/r$i.wav --instruct "male" || exit 1; done < test_suite_it.txt
python omnivoice_italiano.py test_suite_it.txt suite/tutto.wav --instruct "male"
# Controllo automatico opzionale: pip install openai-whisper; whisper suite/tutto.wav --language it
