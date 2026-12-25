"""Foglio presenze (LibreOffice .ods) nel cruscotto: lettura per la vista a griglia e scrittura dei codici.

Lettura: odfpy, direttamente dal file (valori, colori di sfondo, commenti, link delle call).
Scrittura: mai da Python sul file. Le modifiche le applica LibreOffice senza finestra (scrivi_ods.py,
eseguito con il Python di LibreOffice), così formule, formati, commenti e link restano intatti, come
fa la macro del pulsante "Sincronizza". Prima di ogni salvataggio si fa una copia di sicurezza.
"""
import json
import shutil
import subprocess
import tempfile
from datetime import date, datetime
from pathlib import Path

from odf import opendocument, table, text, office
from odf.namespaces import FONS, STYLENS, TABLENS, TEXTNS, OFFICENS

QUI = Path(__file__).resolve().parent
CODICI = ("m", "p", "g")
MESI_BREVI = {"gen": 1, "feb": 2, "mar": 3, "apr": 4, "mag": 5, "giu": 6, "lug": 7, "ago": 8,
              "set": 9, "ott": 10, "nov": 11, "dic": 12}
MAX_COLONNE = 120                      # oltre non leggiamo (le righe ripetute all'infinito di LibreOffice)


# ------------------------------------------------------------------ lettura
def _testo(nodo):
    """Testo di una cella o di un commento (paragrafi uniti da a capo), con il primo link trovato."""
    righe, link = [], None
    for p in nodo.getElementsByType(text.P):
        if p.parentNode is not nodo and p.parentNode.qname == (OFFICENS, "annotation"):
            continue                    # i paragrafi del commento si leggono a parte
        righe.append(_testo_nodo(p))
        for a in p.getElementsByType(text.A):
            link = link or a.getAttrNS("http://www.w3.org/1999/xlink", "href")
    return "\n".join(righe).strip(), link


def _testo_nodo(n):
    out = []
    for c in n.childNodes:
        if c.nodeType == c.TEXT_NODE:
            out.append(str(c.data))
        elif c.qname == (TEXTNS, "s"):
            out.append(" " * int(c.getAttrNS(TEXTNS, "c") or 1))
        elif c.qname == (TEXTNS, "line-break"):
            out.append("\n")
        elif c.qname == (OFFICENS, "annotation"):
            continue
        else:
            out.append(_testo_nodo(c))
    return "".join(out)


def _sfondi(doc):
    """nome stile di cella -> colore di sfondo (#rrggbb), dagli stili automatici e comuni."""
    out = {}
    for radice in (doc.automaticstyles, doc.styles):
        for st in radice.childNodes:
            if st.qname != (STYLENS, "style"):
                continue
            for pr in st.childNodes:
                if pr.qname == (STYLENS, "table-cell-properties"):
                    col = pr.getAttrNS(FONS, "background-color")
                    if col and col != "transparent":
                        out[st.getAttrNS(STYLENS, "name")] = col
    return out


def leggi_tabelle(percorso, solo=None):
    """{nome foglio: [[cella, ...], ...]} con cella = dict(v, link, nota, sfondo) o None."""
    doc = opendocument.load(str(percorso))
    sfondi = _sfondi(doc)
    out = {}
    for t in doc.spreadsheet.getElementsByType(table.Table):
        nome = t.getAttrNS(TABLENS, "name")
        if solo and nome not in solo:
            out[nome] = None
            continue
        righe = []
        for r in t.getElementsByType(table.TableRow):
            ripeti_r = int(r.getAttrNS(TABLENS, "number-rows-repeated") or 1)
            riga = []
            for c in r.childNodes:
                if c.qname not in ((TABLENS, "table-cell"), (TABLENS, "covered-table-cell")):
                    continue
                ripeti = int(c.getAttrNS(TABLENS, "number-columns-repeated") or 1)
                valore, link = _testo(c)
                nota = None
                for a in c.getElementsByType(office.Annotation):
                    nota = "\n".join(_testo_nodo(p) for p in a.getElementsByType(text.P)).strip() or None
                sfondo = sfondi.get(c.getAttrNS(TABLENS, "style-name") or "")
                cella = {"v": valore, "link": link, "nota": nota, "sfondo": sfondo} if (valore or nota or sfondo) else None
                for _ in range(min(ripeti, MAX_COLONNE - len(riga))):
                    riga.append(cella)
                if len(riga) >= MAX_COLONNE:
                    break
            vuota = not any(riga)
            for _ in range(1 if vuota and ripeti_r > 1 else ripeti_r):
                righe.append(riga)
            if len(righe) > 400:
                break
        while righe and not any(righe[-1]):
            righe.pop()
        out[nome] = righe
    return out


def _v(riga, c):
    return (riga[c]["v"] if c < len(riga) and riga[c] else "") or ""


def mese_del_foglio(nome, anno_file):
    """"gen-27" -> (2027, 1); None se non è un foglio mensile."""
    pezzi = nome.lower().replace(" ", "-").split("-")
    if pezzi and pezzi[0][:3] in MESI_BREVI:
        anno = anno_file
        if len(pezzi) > 1 and pezzi[1].isdigit():
            anno = 2000 + int(pezzi[1]) if len(pezzi[1]) == 2 else int(pezzi[1])
        return anno, MESI_BREVI[pezzi[0][:3]]
    return None


def struttura_mese(righe):
    """Trova la riga con i numeri dei giorni e i blocchi cliente (nome / durata / valori).

    Restituisce dict(colonne_giorni={giorno: colonna}, col_totale, clienti=[...], totale_riga).
    """
    giorni, riga_giorni = {}, None
    for r, riga in enumerate(righe[:6]):
        trovati = {}
        for c in range(1, len(riga)):
            v = _v(riga, c)
            if v.isdigit() and 1 <= int(v) <= 31:
                trovati[int(v)] = c
        if len(trovati) >= 28:
            giorni, riga_giorni = trovati, r
            break
    if not giorni:
        return None
    ultima = max(giorni.values())
    clienti = []
    for r, riga in enumerate(righe):
        if _v(riga, 0).strip().lower() == "durata" and r > 0:
            nome = _v(righe[r - 1], 0).strip() or f"riga {r}"
            valori = righe[r + 1] if r + 1 < len(righe) else []
            totale = _v(valori, ultima + 1)
            clienti.append({
                "nome": nome, "riga": r,
                "settimana": {g: _v(righe[r - 1], c) for g, c in giorni.items()},
                "celle": {g: (riga[c] if c < len(riga) else None) for g, c in giorni.items()},
                # colore messo sulla riga del nome (lettere dei giorni), sopra il codice: così lo usa Bruno
                "sopra": {g: ((righe[r - 1][c] or {}).get("sfondo") if c < len(righe[r - 1]) else None)
                          for g, c in giorni.items()},
                "valori": {g: _v(valori, c) for g, c in giorni.items()},
                "totale": totale,
            })
    tot = next((_v(riga, ultima + 1) for riga in righe if _v(riga, 0).strip().upper() == "TOTALE"), "")
    return {"riga_giorni": riga_giorni, "colonne_giorni": giorni, "col_totale": ultima + 1,
            "clienti": clienti, "totale": tot}


def leggi_foglio(percorso, solo_mese=None):
    """Mesi del file (elenco) e struttura del mese richiesto (nome foglio)."""
    percorso = Path(percorso)
    anno_file = int("".join(ch for ch in percorso.stem if ch.isdigit())[-4:] or date.today().year)
    tabelle = leggi_tabelle(percorso, solo={solo_mese} if solo_mese else None)
    mesi = [(n, mese_del_foglio(n, anno_file)) for n in tabelle]
    mesi = [(n, m) for n, m in mesi if m]
    out = {"mesi": [n for n, _ in mesi], "altri": [n for n in tabelle if n not in dict(mesi)], "anno": anno_file}
    if solo_mese and tabelle.get(solo_mese) is not None:
        out["struttura"] = struttura_mese(tabelle[solo_mese])
        out["mese"] = dict(mesi).get(solo_mese)
    return out


# ------------------------------------------------------------------ scrittura
def aperto_in_libreoffice(percorso):
    """LibreOffice tiene un file .~lock.<nome># accanto al documento aperto."""
    p = Path(percorso)
    blocco = p.with_name(f".~lock.{p.name}#")
    if not blocco.exists():
        return None
    try:
        campi = blocco.read_text(errors="replace").split(",")
        return {"chi": campi[1], "dove": campi[2], "da": campi[3]}
    except (OSError, IndexError):
        return {"chi": "", "dove": "", "da": ""}


def python_libreoffice(app):
    for cand in (Path(app) / "Contents/Resources/python", Path(app) / "Contents/MacOS/python",
                 Path("/usr/lib/libreoffice/program/python"), Path("/usr/bin/python3")):
        if cand.exists():
            return str(cand)
    return None


def soffice(app):
    for cand in (Path(app) / "Contents/MacOS/soffice", Path("/usr/bin/soffice")):
        if cand.exists():
            return str(cand)
    return None


def scrivi_codici(percorso, modifiche, app_libreoffice, cartella_copie):
    """modifiche: [{"foglio", "riga", "colonna", "valore"}] (indici da 0). Restituisce il percorso della copia.

    Solleva RuntimeError con un messaggio leggibile se non si può scrivere.
    """
    percorso = Path(percorso)
    for m in modifiche:
        if m["valore"] not in ("",) + CODICI:
            raise RuntimeError(f"Codice non ammesso: {m['valore']!r} (solo m, p, g o vuoto).")
    if aperto_in_libreoffice(percorso):
        raise RuntimeError("Il foglio è aperto in LibreOffice: chiudilo (salvando) e premi di nuovo «Salva».")
    py, so = python_libreoffice(app_libreoffice), soffice(app_libreoffice)
    if not (py and so):
        raise RuntimeError(f"Non trovo LibreOffice in {app_libreoffice}.")
    cartella_copie = Path(cartella_copie)
    cartella_copie.mkdir(parents=True, exist_ok=True)
    copia = cartella_copie / f"{percorso.stem}-{datetime.now():%Y%m%d-%H%M%S}{percorso.suffix}"
    shutil.copy2(percorso, copia)
    with tempfile.TemporaryDirectory(prefix="cruscotto-lo-") as tmp:
        lavoro = Path(tmp) / "modifiche.json"
        lavoro.write_text(json.dumps({"file": str(percorso), "soffice": so, "profilo": str(Path(tmp) / "profilo"),
                                      "modifiche": modifiche}))
        r = subprocess.run([py, str(QUI / "scrivi_ods.py"), str(lavoro)], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError("LibreOffice non ha salvato: " + (r.stderr.strip().splitlines() or ["errore sconosciuto"])[-1])
    return copia
