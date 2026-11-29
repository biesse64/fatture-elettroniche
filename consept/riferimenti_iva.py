"""
Riferimenti normativi IVA secondo la data della fattura.

Dal 1° gennaio 2027 si applica il Testo unico IVA (D.Lgs. 19 gennaio 2026, n. 10, art. 171): le regole
restano, cambiano numeri e collocazione degli articoli. Conta la data del documento (anche per le note di
credito: una nota datata 2027 usa i nuovi riferimenti anche se storna una fattura del 2026). I codici
Natura, Tipo documento e Regime fiscale del tracciato non cambiano.

Corrispondenze usate dal programma (verificate sul testo del D.Lgs. 10/2026):
    art. 8 c. 1 lett. c DPR 633/72  (esportatori abituali)        -> art. 45 c. 1 lett. d) D.Lgs. 10/2026
    art. 8 c. 1 lett. a / b DPR 633/72 (esportazioni)             -> art. 45 c. 1 lett. a) / b) D.Lgs. 10/2026
    art. 7-ter DPR 633/72           (servizi, territorialita')     -> art. 17 D.Lgs. 10/2026
    art. 15 DPR 633/72              (anticipazioni escluse)        -> art. 29 c. 1 lett. c) D.Lgs. 10/2026
Gli altri riferimenti al DPR 633/72 non vengono convertiti: per le fatture dal 2027 il programma chiede
di scriverli (pagina Codici IVA di Consept) invece di indovinare commi non verificati.
Il regime forfettario resta all'art. 1 c. 54-89 L. 190/2014, a cui rinvia l'art. 157 del Testo unico.
"""
import re

DAL = "2027-01-01"
TU = "D.Lgs. 10/2026"
_DPR = r"(?:del\s+)?D\.?\s*P\.?\s*R\.?\s*(?:n\.?\s*)?633(?:/(?:19)?72)?"

SOSTITUZIONI = [
    (re.compile(r"art\.?\s*8\s*,?\s*(?:c\.?|comma)\s*1\s*,?\s*(?:lett\.?|lettera)\s*c\)?\s*,?\s*" + _DPR, re.I),
     f"art. 45 c. 1 lett. d) {TU}"),
    (re.compile(r"art\.?\s*8\s*,?\s*(?:c\.?|comma)\s*1\s*,?\s*(?:lett\.?|lettera)\s*([ab])\)?\s*,?\s*" + _DPR, re.I),
     lambda m: f"art. 45 c. 1 lett. {m.group(1).lower()}) {TU}"),
    (re.compile(r"art(?:t)?\.?\s*7-ter(?:\s*[-–]\s*7-(?:septies|octies))?\s*,?\s*" + _DPR, re.I),
     f"art. 17 {TU}"),
    (re.compile(r"art\.?\s*15\s*(?:,?\s*(?:c\.?|comma)\s*1\s*,?\s*n\.?\s*3)?\s*,?\s*" + _DPR, re.I),
     f"art. 29 c. 1 lett. c) {TU}"),
]


VECCHIE_NORME = re.compile(r"D\.?\s*P\.?\s*R\.?\s*(?:n\.?\s*)?633|D\.?\s*L\.?\s*(?:n\.?\s*)?(?:331|41)/(?:19)?9[35]", re.I)


def da_aggiornare(testo):
    """True se il testo cita ancora DPR 633/72, DL 331/93 o DL 41/95, che dal 2027 non si citano più."""
    return bool(VECCHIE_NORME.search(str(testo or "")))


def dal_2027(data):
    return str(data or "")[:10] >= DAL


def converti(testo):
    """Il riferimento scritto con il DPR 633/72 riscritto con gli articoli del Testo unico."""
    out = str(testo or "")
    for regola, nuovo in SOSTITUZIONI:
        out = regola.sub(nuovo, out)
    return out


def per_data(testo, data):
    """Il riferimento da usare per un documento con questa data (AAAA-MM-GG)."""
    return converti(testo) if dal_2027(data) else (testo or "")
