#!/bin/bash
# Doppio clic per aprire il cruscotto con la finestra del Terminale (utile se qualcosa non va).
cd "$(dirname "$0")"
export PATH="/Library/Frameworks/Python.framework/Versions/Current/bin:/usr/local/bin:/opt/homebrew/bin:$PATH"
python3 -c "import flask, odf" 2>/dev/null || python3 -m pip install --user -r requirements.txt
python3 cruscotto.py
