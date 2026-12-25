"""Applica al foglio presenze i codici cambiati nel cruscotto, usando LibreOffice senza finestra.

Si esegue con il Python di LibreOffice (che ha il modulo uno):
    /Applications/LibreOffice.app/Contents/Resources/python scrivi_ods.py modifiche.json

modifiche.json: {"file", "soffice", "profilo", "modifiche": [{"foglio", "riga", "colonna", "valore"}]}
Tocca solo il contenuto delle celle indicate: formati, commenti e formule del resto restano come sono.
Usa un profilo LibreOffice temporaneo, così funziona anche se LibreOffice è aperto con altri documenti.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import uno
from com.sun.star.beans import PropertyValue

VALORE, DATA, TESTO = 1, 2, 4              # com.sun.star.sheet.CellFlags: il commento (8) resta


def prop(nome, valore):
    p = PropertyValue()
    p.Name, p.Value = nome, valore
    return p


def main():
    lavoro = json.loads(Path(sys.argv[1]).read_text())
    tubo = f"cruscotto{int(time.time() * 1000) % 1000000}"
    profilo = Path(lavoro["profilo"]).resolve().as_uri()
    proc = subprocess.Popen([lavoro["soffice"], "--headless", "--invisible", "--nologo", "--norestore",
                             "--nodefault", f"-env:UserInstallation={profilo}", f"--accept=pipe,name={tubo};urp;"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        locale = uno.getComponentContext()
        risolutore = locale.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", locale)
        ctx = None
        for _ in range(120):                # il primo avvio con un profilo nuovo può richiedere qualche secondo
            try:
                ctx = risolutore.resolve(f"uno:pipe,name={tubo};urp;StarOffice.ComponentContext")
                break
            except Exception:
                time.sleep(0.5)
        if ctx is None:
            raise SystemExit("LibreOffice non risponde")
        desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        url = Path(lavoro["file"]).resolve().as_uri()
        doc = desktop.loadComponentFromURL(url, "_blank", 0, (prop("Hidden", True),))
        if doc is None:
            raise SystemExit("il foglio non si apre")
        try:
            fogli = doc.getSheets()
            for m in lavoro["modifiche"]:
                if not fogli.hasByName(m["foglio"]):
                    raise SystemExit(f"manca il foglio {m['foglio']}")
                cella = fogli.getByName(m["foglio"]).getCellByPosition(int(m["colonna"]), int(m["riga"]))
                if cella.getFormula().startswith("="):
                    raise SystemExit(f"la cella {m['foglio']} riga {m['riga'] + 1} contiene una formula: non la tocco")
                if m["valore"]:
                    cella.setString(m["valore"])
                else:
                    cella.clearContents(VALORE | DATA | TESTO)
            doc.calculateAll()
            doc.store()
        finally:
            doc.close(True)
        print(f"salvate {len(lavoro['modifiche'])} celle")
    finally:
        try:
            desktop.terminate()
        except Exception:
            pass
        try:
            proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
