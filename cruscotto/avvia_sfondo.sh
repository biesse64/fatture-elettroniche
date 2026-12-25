#!/bin/bash
# Avvio senza finestra del Terminale: lo usa l'icona nel Dock creata da installa_mac.command.
cd "$(dirname "$0")"
export PATH="/Library/Frameworks/Python.framework/Versions/Current/bin:/usr/local/bin:/opt/homebrew/bin:$PATH"
PORTA=$(python3 -c "import config_cruscotto as C; print(C.PORTA)")
if curl -s -o /dev/null "http://127.0.0.1:$PORTA/"; then
  open "http://127.0.0.1:$PORTA/"          # gia' aperto: riapre solo la pagina
  exit 0
fi
mkdir -p dati
# librerie mancanti (es. odfpy per il foglio presenze, dalla versione 0.3): si installano da sole
python3 -c "import flask, odf" 2>/dev/null || python3 -m pip install --user --quiet -r requirements.txt >> dati/programma.log 2>&1
nohup python3 cruscotto.py >> dati/programma.log 2>&1 &
