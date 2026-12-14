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
Regime forfettario: dal 2027 i commi 54-89 dell'art. 1 L. 190/2014 sono abrogati e la disciplina passa agli
artt. 232-243 del Testo unico delle imposte sui redditi (D.Lgs. 19 giugno 2026, n. 117):
    art. 1 c. 54-89 L. 190/2014 (niente IVA, ex c. 58)            -> art. 234 c. 1 lett. a) D.Lgs. 117/2026
    art. 1 c. 67 L. 190/2014 (niente ritenuta d'acconto)          -> art. 235, comma 4, D.Lgs. 117/2026
Natura N2.2, regime RF19 e bollo restano invariati (specifiche tecniche 1.10 dell'Agenzia).
"""
import re

DAL = "2027-01-01"
TU = "D.Lgs. 10/2026"
TUIR = "D.Lgs. 117/2026"                 # Testo unico delle imposte sui redditi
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
    # regime forfettario: dal 2027 nel Testo unico delle imposte sui redditi (D.Lgs. 117/2026, artt. 232-243)
    (re.compile(r"art\.?\s*1\s*,?\s*c(?:ommi|\.)?\s*54\s*[-–]\s*89\s*,?\s*(?:della\s+)?L(?:egge|\.)?\s*"
                r"(?:n\.?\s*)?190(?:/2014|\s+del\s+23/12/2014)?", re.I),
     f"Art. 234 c. 1 lett. a) {TUIR}"),
    (re.compile(r"(della\s+)?legge\s*(?:n\.?\s*)?190\s*(?:/2014|del\s*23/12/2014)?\s*,?\s*art\.?\s*1\s*,?\s*"
                r"c(?:omma|\.)\s*67", re.I),
     lambda m: ("dell'" if m.group(1) else "") + f"art. 235, comma 4, del {TUIR}"),
    (re.compile(r"(della\s+)?art\.?\s*1\s*,?\s*c(?:omma|\.)\s*67\s*,?\s*(?:della\s+)?L(?:egge|\.)?\s*"
                r"(?:n\.?\s*)?190(?:/2014)?", re.I),
     lambda m: ("dell'" if m.group(1) else "") + f"art. 235, comma 4, del {TUIR}"),
]


VECCHIE_NORME = re.compile(r"D\.?\s*P\.?\s*R\.?\s*(?:n\.?\s*)?633|D\.?\s*L\.?\s*(?:n\.?\s*)?(?:331|41)/(?:19)?9[35]"
                           r"|L(?:egge|\.)?\s*(?:n\.?\s*)?190(?:/2014|\s+del\s+23/12/2014)", re.I)


def da_aggiornare(testo):
    """True se il testo cita ancora DPR 633/72, DL 331/93, DL 41/95 o L. 190/2014, che dal 2027 non si citano più."""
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
