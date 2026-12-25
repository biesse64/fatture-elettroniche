"""Cruscotto: una pagina sola per le applicazioni di Bruno.

a) fatture (Ing e Consept): situazione in breve e avvio dei programmi;
b) download delle fatture dal portale AdE per il commercialista (script Playwright);
c) lead ASCM del lunedì verso Brevo (workflow KNIME in modalità batch).

Gira solo su questo Mac (127.0.0.1). I lavori lunghi partono in sottofondo e il loro
avanzamento si legge nella pagina; l'esito resta in dati/storico.json.
"""
import calendar
import glob
import json
import os
import shlex
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, url_for

import config_cruscotto as C
import presenze as P

QUI = Path(__file__).resolve().parent
DATI = QUI / "dati"
LOG = DATI / "log"
STORICO = DATI / "storico.json"
VERSIONE = (QUI / "VERSIONE").read_text().strip() if (QUI / "VERSIONE").exists() else ""

app = Flask(__name__)
app.secret_key = "cruscotto-locale"          # solo per i messaggi flash, nessun dato riservato

MESI = ["", "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
        "settembre", "ottobre", "novembre", "dicembre"]
NOMI_LAVORI = {"ade": "Download fatture AdE", "lead": "Lead in Brevo"}
GIORNI_SETT = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]


# ------------------------------------------------------------------ storico e lavori
_blocco = threading.Lock()
_lavori = {}                                 # chiave -> {"proc", "log", "inizio", "descrizione"}


def leggi_storico():
    try:
        return json.loads(STORICO.read_text())
    except (OSError, ValueError):
        return {}


def scrivi_storico(chiave, voce):
    with _blocco:
        s = leggi_storico()
        s.setdefault(chiave, []).insert(0, voce)
        s[chiave] = s[chiave][:30]
        DATI.mkdir(exist_ok=True)
        tmp = STORICO.with_suffix(".tmp")
        tmp.write_text(json.dumps(s, ensure_ascii=False, indent=1))
        tmp.replace(STORICO)


def ultimo(chiave):
    voci = leggi_storico().get(chiave) or []
    return voci[0] if voci else None


def in_corso(chiave):
    lav = _lavori.get(chiave)
    return lav if lav and lav["proc"].poll() is None else None


FINE = "__CRUSCOTTO_CODICE__"


class NelTerminale:
    """Un lavoro che gira in una finestra del Terminale (vedi avvia_lavoro); si comporta come un Popen."""

    def __init__(self, log, pidfile):
        self.log, self.pidfile, self.codice = log, pidfile, None

    @property
    def pid(self):
        try:
            return int(self.pidfile.read_text().strip())
        except (OSError, ValueError):
            return None

    def poll(self):
        if self.codice is None:
            try:
                for riga in self.log.read_text(errors="replace").splitlines()[-5:]:
                    if riga.startswith(FINE):
                        self.codice = int(riga.split()[1])
            except (OSError, ValueError, IndexError):
                pass
        return self.codice

    def wait(self):
        while self.poll() is None:
            time.sleep(1)
        return self.codice

    def terminate(self):
        if self.pid:
            subprocess.run(["pkill", "-TERM", "-P", str(self.pid)], check=False)


def avvia_lavoro(chiave, comando, cwd, descrizione, dettagli=None, dopo=None, terminale=False):
    """Lancia il comando in sottofondo; a fine lavoro registra l'esito (e chiama dopo(codice, testo_log)).

    Con terminale=True il comando gira in una finestra del Terminale, come se lo si lanciasse a mano:
    serve allo script AdE, perché Firefox avviato dall'app del Dock non ha i permessi di macOS
    («sandbox_extension_issue_file_to_process ... Operation not permitted»). L'uscita va comunque nel registro.
    """
    if in_corso(chiave):
        raise RuntimeError("È già in corso: aspetta che finisca.")
    LOG.mkdir(parents=True, exist_ok=True)
    adesso = datetime.now()
    percorso_log = LOG / f"{chiave}-{adesso:%Y%m%d-%H%M%S}.log"
    intestazione = f"$ {' '.join(str(c) for c in comando)}\n\n"
    if terminale:
        percorso_log.write_text(intestazione)
        pidfile = percorso_log.with_suffix(".pid")
        lancio = percorso_log.with_suffix(".command")
        lancio.write_text("\n".join([
            "#!/bin/bash",
            f"# {descrizione} — avviato dal Cruscotto. Questa finestra si può chiudere quando ha finito.",
            "echo $$ > " + shlex.quote(str(pidfile)),
            "cd " + shlex.quote(str(cwd)),
            "export PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8",
            " ".join(shlex.quote(str(c)) for c in comando) + " 2>&1 | tee -a " + shlex.quote(str(percorso_log)),
            "codice=${PIPESTATUS[0]}",
            f'echo "{FINE} $codice" >> ' + shlex.quote(str(percorso_log)),
            'echo; echo "Finito (codice $codice): puoi chiudere questa finestra e tornare al Cruscotto."',
            ""]))
        lancio.chmod(0o755)
        subprocess.run(["open", "-a", "Terminal", str(lancio)], check=True)
        proc, f = NelTerminale(percorso_log, pidfile), None
    else:
        f = open(percorso_log, "w", buffering=1)
        f.write(intestazione)
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen([str(c) for c in comando], cwd=str(cwd), stdout=f, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, env=env)
    _lavori[chiave] = {"proc": proc, "log": percorso_log, "inizio": adesso, "descrizione": descrizione}

    def attendi():
        codice = proc.wait()
        if f:
            f.close()
        testo = percorso_log.read_text(errors="replace")
        voce = {"quando": adesso.isoformat(timespec="seconds"), "fine": datetime.now().isoformat(timespec="seconds"),
                "descrizione": descrizione, "codice": codice, "ok": codice == 0, "log": percorso_log.name}
        voce.update(dettagli or {})
        if dopo:
            try:
                voce.update(dopo(codice, testo) or {})
            except Exception as e:                      # l'esito resta registrato comunque
                voce["nota"] = f"controllo finale non riuscito: {e}"
        scrivi_storico(chiave, voce)

    threading.Thread(target=attendi, daemon=True).start()
    return percorso_log


# ------------------------------------------------------------------ a) fatture
def riepilogo_fatture(prog):
    url = f"http://127.0.0.1:{prog['porta']}/api/riepilogo"
    try:
        with urllib.request.urlopen(url, timeout=1.5) as r:
            return {"acceso": True, **json.loads(r.read().decode())}
    except Exception:
        # acceso ma di una versione senza /api/riepilogo?
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{prog['porta']}/", timeout=1.0)
            return {"acceso": True, "vecchio": True}
        except Exception:
            return {"acceso": False}


def programma(chiave):
    for p in C.FATTURE:
        if p["chiave"] == chiave:
            return p
    abort(404)


# ------------------------------------------------------------------ b) AdE
def mese_scorso(oggi=None):
    oggi = oggi or date.today()
    fine = oggi.replace(day=1) - timedelta(days=1)
    return fine.replace(day=1), fine


def cartella_mese(soggetto, anno, mese):
    return C.ADE_CARTELLA / "fatture_ade" / soggetto / str(anno) / f"{mese:02d}"


def conta_file(cartella):
    """Numero di fatture per tipo (file .xml/.p7m nelle sottocartelle)."""
    out = {}
    if cartella.is_dir():
        for sotto in sorted(p for p in cartella.iterdir() if p.is_dir()):
            n = sum(1 for f in sotto.iterdir() if f.is_file() and not f.name.startswith("."))
            if n:
                out[sotto.name] = n
    return out


def stato_ade():
    dal, al = mese_scorso()
    soggetti = []
    for cart, nome, piva in C.ADE_SOGGETTI:
        conteggi = conta_file(cartella_mese(cart, dal.year, dal.month))
        soggetti.append({"cartella": cart, "nome": nome, "piva": piva, "conteggi": conteggi,
                         "totale": sum(conteggi.values())})
    manca = [s for s in soggetti if not s["totale"]]
    return {"dal": dal, "al": al, "mese": f"{MESI[dal.month]} {dal.year}", "soggetti": soggetti,
            "promemoria": bool(manca) and date.today().day >= C.ADE_PROMEMORIA_GIORNO,
            "script_ok": (C.ADE_CARTELLA / C.ADE_SCRIPT).exists(), "zip": zip_recenti()}


def zip_recenti():
    if not C.ADE_ZIP.is_dir():
        return []
    return sorted((p.name for p in C.ADE_ZIP.glob("*.zip")), reverse=True)[:4]


def gg_mm_aaaa(iso):
    d = date.fromisoformat(iso)
    return f"{d:%d/%m/%Y}"


# ------------------------------------------------------------------ c) lead
def knime_eseguibile():
    for modello in C.KNIME_ESEGUIBILI:
        trovati = sorted(glob.glob(modello))
        if trovati:
            return trovati[-1]                     # la versione più recente
    return None


def knime_aperto():
    try:
        r = subprocess.run(["pgrep", "-f", r"KNIME[^/]*\.app/Contents/MacOS/knime"], capture_output=True, text=True)
        mio = in_corso("lead")
        pid = {str(mio["proc"].pid)} if mio and mio["proc"].pid else set()
        return bool(set(r.stdout.split()) - pid)
    except OSError:
        return False


def righe_csv(percorso):
    try:
        with open(percorso, encoding="utf-8-sig", errors="replace") as f:
            return max(sum(1 for riga in f if riga.strip()) - 1, 0)
    except OSError:
        return None


def stato_lead():
    try:
        scaricati = sorted(C.LEAD_DOWNLOAD.glob(C.LEAD_MODELLO), key=lambda p: p.stat().st_mtime, reverse=True)
    except OSError:                                # permesso sulla cartella Download non ancora dato
        scaricati = []
    attuali = sorted(p for p in C.LEAD_CARTELLA.glob("*.csv")) if C.LEAD_CARTELLA.is_dir() else []
    archiviati = {p.name for p in C.LEAD_ARCHIVIO.glob("*.csv")} if C.LEAD_ARCHIVIO.is_dir() else set()
    nuovo = None
    if scaricati:
        f = scaricati[0]
        nome = nome_pulito(f.name)
        nuovo = {"nome": f.name, "nome_finale": nome, "righe": righe_csv(f),
                 "data": datetime.fromtimestamp(f.stat().st_mtime),
                 "gia_usato": nome in archiviati or any(a.name == nome for a in attuali)}
    u = ultimo("lead")
    return {"nuovo": nuovo, "attuali": [{"nome": a.name, "righe": righe_csv(a)} for a in attuali],
            "knime": knime_eseguibile(), "knime_aperto": knime_aperto(), "ultimo": u,
            "workflow_ok": (C.LEAD_WORKFLOW / "workflow.knime").exists(),
            "lunedi": date.today().weekday() == 0}


def nome_pulito(nome):
    """"2026-12-28_Consept-IT (1).csv" -> "2026-12-28_Consept-IT.csv"."""
    base = nome[:-4] if nome.lower().endswith(".csv") else nome
    if base.endswith(")") and " (" in base:
        base = base[:base.rindex(" (")]
    return base + ".csv"


def prepara_csv(origine):
    """Sposta in archivio i CSV della cartella del flusso e copia quello nuovo al loro posto."""
    C.LEAD_ARCHIVIO.mkdir(parents=True, exist_ok=True)
    for vecchio in C.LEAD_CARTELLA.glob("*.csv"):
        dest = C.LEAD_ARCHIVIO / vecchio.name
        if dest.exists():
            dest = C.LEAD_ARCHIVIO / f"{vecchio.stem}-{datetime.now():%H%M%S}.csv"
        shutil.move(str(vecchio), str(dest))
    dest = C.LEAD_CARTELLA / nome_pulito(origine.name)
    shutil.copy2(origine, dest)
    return dest


def esito_knime(codice, testo):
    if codice == 0:
        return {"esito": "Flusso eseguito: controlla la mail con il conteggio (201 creati, 204 aggiornati)."}
    motivo = "il flusso non è arrivato in fondo"
    t = testo.lower()
    if "locked" in t or "in use" in t:
        motivo = "il flusso è aperto in KNIME: chiudilo e riprova"
    elif "401" in t:
        motivo = "Brevo ha risposto 401: IP non autorizzato o chiave API sbagliata"
    elif "535" in t:
        motivo = "la mail di esito non è partita (password per le app Google)"
    return {"esito": f"Non riuscito ({motivo}). Guarda il registro."}


# ------------------------------------------------------------------ d) presenze
def file_presenze(anno):
    return C.PRESENZE_CARTELLA / C.PRESENZE_FILE.format(anno=anno)


def anni_presenze():
    anni = []
    for f in C.PRESENZE_CARTELLA.glob(C.PRESENZE_FILE.format(anno="*")):
        cifre = "".join(ch for ch in f.stem if ch.isdigit())
        if len(cifre) == 4:
            anni.append(int(cifre))
    return sorted(anni)


def foglio_del_mese(mesi, anno, mese):
    for nome in mesi:
        if P.mese_del_foglio(nome, anno) == (anno, mese):
            return nome
    return mesi[0] if mesi else None


def riepilogo_presenze():
    """Giornate del mese in corso per cliente (per il riquadro della home)."""
    oggi = date.today()
    f = file_presenze(oggi.year)
    if not f.exists():
        return {"file": None}
    try:
        elenco = P.leggi_foglio(f)
        nome = foglio_del_mese(elenco["mesi"], oggi.year, oggi.month)
        s = P.leggi_foglio(f, nome).get("struttura") if nome else None
    except Exception as e:
        return {"file": f.name, "errore": str(e)}
    clienti = [(c["nome"], c["totale"]) for c in (s or {}).get("clienti", []) if c["totale"] not in ("", "0")]
    oggi_codici = [(c["nome"], (c["celle"].get(oggi.day) or {}).get("v")) for c in (s or {}).get("clienti", [])]
    return {"file": f.name, "foglio": nome, "clienti": clienti, "totale": (s or {}).get("totale"),
            "oggi": [(n, v) for n, v in oggi_codici if v in P.CODICI],
            "aperto": P.aperto_in_libreoffice(f)}


@app.route("/presenze")
def presenze():
    anni = anni_presenze()
    if not anni:
        flash(f"Non trovo fogli presenze in {C.PRESENZE_CARTELLA}.", "errore")
        return redirect(url_for("home"))
    oggi = date.today()
    anno = request.args.get("anno", type=int) or (oggi.year if oggi.year in anni else anni[-1])
    if anno not in anni:
        abort(404)
    f = file_presenze(anno)
    elenco = P.leggi_foglio(f)
    nome = request.args.get("mese")
    if nome not in elenco["mesi"]:
        nome = foglio_del_mese(elenco["mesi"], anno, oggi.month if anno == oggi.year else 1)
    dati = P.leggi_foglio(f, nome)
    s = dati.get("struttura")
    anno_m, mese_m = dati.get("mese") or (anno, 1)
    giorni = []
    if s:
        for g in sorted(s["colonne_giorni"]):
            try:
                d = date(anno_m, mese_m, g)
            except ValueError:
                continue
            grigio = any((c["celle"].get(g) or {}).get("sfondo") == "#eeeeee" for c in s["clienti"])
            giorni.append({"g": g, "col": s["colonne_giorni"][g], "sett": GIORNI_SETT[d.weekday()],
                           "festivo": d.weekday() >= 5 or grigio, "oggi": d == oggi})   # grigio = festivo nel foglio
    return render_template("presenze.html", anni=anni, anno=anno, mesi=elenco["mesi"], nome=nome, s=s,
                           giorni=giorni, file=f.name, mtime=f.stat().st_mtime, aperto=P.aperto_in_libreoffice(f),
                           ultimo_sync=ultimo("sync"))


@app.route("/presenze/salva", methods=["POST"])
def presenze_salva():
    dati = request.get_json(silent=True) or {}
    try:
        anno = int(dati.get("anno"))
    except (TypeError, ValueError):
        abort(400)
    f = file_presenze(anno)
    if not f.exists():
        abort(404)
    if abs(f.stat().st_mtime - float(dati.get("mtime") or 0)) > 1:
        return jsonify({"ok": False, "errore": "Il foglio è cambiato da quando hai aperto la pagina (salvato da "
                        "LibreOffice o dalla sincronizzazione). Ricarica la pagina e rifai le modifiche."}), 409
    modifiche = [{"foglio": str(m["foglio"]), "riga": int(m["riga"]), "colonna": int(m["colonna"]),
                  "valore": str(m.get("valore") or "").strip().lower()} for m in dati.get("modifiche") or []]
    if not modifiche:
        return jsonify({"ok": False, "errore": "Nessuna modifica da salvare."}), 400
    try:
        copia = P.scrivi_codici(f, modifiche, C.LIBREOFFICE_APP, C.PRESENZE_COPIE)
    except (RuntimeError, subprocess.TimeoutExpired, OSError) as e:
        return jsonify({"ok": False, "errore": str(e)}), 409
    scrivi_storico("presenze", {"quando": datetime.now().isoformat(timespec="seconds"), "ok": True, "log": "",
                                "descrizione": f"{f.name}: {len(modifiche)} celle", "copia": copia.name})
    return jsonify({"ok": True, "salvate": len(modifiche)})


@app.route("/presenze/apri", methods=["POST"])
def presenze_apri():
    f = file_presenze(request.form.get("anno", type=int) or date.today().year)
    if f.exists():
        subprocess.run(["open", "-a", C.LIBREOFFICE_APP, str(f)], check=False)
    return redirect(request.referrer or url_for("presenze"))


@app.route("/presenze/sincronizza", methods=["POST"])
def presenze_sincronizza():
    comando = C.PRESENZE_CARTELLA / C.PRESENZE_SINCRONIZZA
    if not comando.exists():
        flash(f"Non trovo «{C.PRESENZE_SINCRONIZZA}».", "errore")
    else:
        subprocess.run(["open", "-a", "Terminal", str(comando)], check=False)
        scrivi_storico("sync", {"quando": datetime.now().isoformat(timespec="seconds"), "ok": True, "log": "",
                                "descrizione": "sincronizzazione avviata nel Terminale"})
        flash("Si apre il Terminale con l'anteprima: rispondi «s» per applicare le modifiche al calendario.", "ok")
    return redirect(request.referrer or url_for("presenze"))


# ------------------------------------------------------------------ pagine
@app.template_filter("euro")
def euro(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return "€ 0,00"
    s = f"{abs(x):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("-€ " if x < 0 else "€ ") + s


@app.template_filter("data_it")
def data_it(v):
    if not v:
        return ""
    try:
        d = v if isinstance(v, (date, datetime)) else datetime.fromisoformat(str(v))
    except ValueError:
        return str(v)
    return f"{d:%d/%m/%Y}"


@app.template_filter("quando")
def quando(v):
    try:
        d = datetime.fromisoformat(v)
    except (TypeError, ValueError):
        return v or ""
    giorno = "oggi" if d.date() == date.today() else ("ieri" if d.date() == date.today() - timedelta(days=1)
                                                      else f"{d:%d/%m/%Y}")
    return f"{giorno} alle {d:%H:%M}"


@app.context_processor
def comuni():
    return {"C": C, "VERSIONE": VERSIONE, "NOMI_LAVORI": NOMI_LAVORI}


@app.route("/")
def home():
    fatture = [{**p, "stato": riepilogo_fatture(p)} for p in C.FATTURE]
    ade = stato_ade()
    return render_template("home.html", fatture=fatture, ade=ade, lead=stato_lead(), presenze=riepilogo_presenze(),
                           ultimo_ade=ultimo("ade"), lavori={k: in_corso(k) for k in NOMI_LAVORI},
                           oggi=date.today())


@app.route("/fatture/<chiave>/avvia", methods=["POST"])
def avvia_fatture(chiave):
    p = programma(chiave)
    script = p["cartella"] / "avvia_sfondo.sh"
    if not script.exists():
        flash(f"Non trovo {script}.", "errore")
    else:
        subprocess.Popen(["/bin/bash", str(script)], cwd=str(p["cartella"]), stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        flash(f"{p['nome']} si sta avviando: tra qualche secondo i numeri compaiono qui.", "ok")
    return redirect(url_for("home"))


@app.route("/ade/scarica", methods=["POST"])
def ade_scarica():
    soggetto = request.form.get("soggetto", "")
    voce = next((s for s in C.ADE_SOGGETTI if s[0] == soggetto), None)
    tipi = [t for t in ("passive", "attive", "transfrontaliere") if request.form.get(t)]
    try:
        dal, al = gg_mm_aaaa(request.form["dal"]), gg_mm_aaaa(request.form["al"])
        if request.form["al"] < request.form["dal"]:
            raise ValueError
    except (KeyError, ValueError):
        flash("Controlla le date: «al» non può venire prima di «dal».", "errore")
        return redirect(url_for("home") + "#ade")
    if not voce or not tipi:
        flash("Scegli il soggetto e almeno un tipo di fattura.", "errore")
        return redirect(url_for("home") + "#ade")
    python = C.ADE_PYTHON if Path(C.ADE_PYTHON).exists() else sys.executable
    comando = [python, C.ADE_SCRIPT, "--tipi", ",".join(tipi), "--dal", dal, "--al", al]
    if voce[2]:
        comando += ["--incaricato", voce[2]]
    try:
        avvia_lavoro("ade", comando, C.ADE_CARTELLA, f"{voce[1]}: {', '.join(tipi)} dal {dal} al {al}",
                     {"soggetto": soggetto, "dal": request.form["dal"], "al": request.form["al"]}, terminale=True)
    except (RuntimeError, OSError) as e:
        flash(f"Download non avviato: {e}", "errore")
        return redirect(url_for("home") + "#ade")
    flash("Si apre una finestra del Terminale e poi Firefox sul portale: fai il login SPID, il resto va da solo.", "ok")
    return redirect(url_for("lavoro", chiave="ade"))


@app.route("/ade/zip", methods=["POST"])
def ade_zip():
    soggetto = request.form.get("soggetto", "")
    try:
        anno, mese = int(request.form["anno"]), int(request.form["mese"])
    except (KeyError, ValueError):
        abort(400)
    if soggetto not in {s[0] for s in C.ADE_SOGGETTI}:
        abort(400)
    cartella = cartella_mese(soggetto, anno, mese)
    if not conta_file(cartella):
        flash("Per quel mese non c'è ancora niente da comprimere.", "errore")
        return redirect(url_for("home") + "#ade")
    C.ADE_ZIP.mkdir(exist_ok=True)
    dest = C.ADE_ZIP / f"fatture_{soggetto}_{anno}-{mese:02d}.zip"
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(cartella.rglob("*")):
            if f.is_file() and not f.name.startswith("."):
                z.write(f, f.relative_to(cartella.parent))
    subprocess.run(["open", "-R", str(dest)], check=False)
    flash(f"Creato {dest.name}: è selezionato nel Finder, pronto da allegare alla mail.", "ok")
    return redirect(url_for("home") + "#ade")


@app.route("/apri", methods=["POST"])
def apri_cartella():
    """Apre nel Finder una delle cartelle note (mai percorsi arbitrari)."""
    note = {"ade": C.ADE_CARTELLA / "fatture_ade", "zip": C.ADE_ZIP, "lead": C.LEAD_CARTELLA,
            "download": C.LEAD_DOWNLOAD, "log": LOG}
    dove = note.get(request.form.get("dove", ""))
    if dove is None:
        abort(400)
    dove.mkdir(parents=True, exist_ok=True)
    subprocess.run(["open", str(dove)], check=False)
    return redirect(request.referrer or url_for("home"))


@app.route("/lead/carica", methods=["POST"])
def lead_carica():
    stato = stato_lead()
    if not stato["knime"]:
        flash("Non trovo KNIME in Applicazioni.", "errore")
        return redirect(url_for("home") + "#lead")
    if stato["knime_aperto"]:
        flash("KNIME è aperto: salva e chiudi KNIME, poi premi di nuovo «Carica in Brevo».", "errore")
        return redirect(url_for("home") + "#lead")
    usa_nuovo = request.form.get("file") == "nuovo"
    if usa_nuovo:
        if not stato["nuovo"]:
            flash("In Download non c'è un CSV dei lead.", "errore")
            return redirect(url_for("home") + "#lead")
        origine = sorted(C.LEAD_DOWNLOAD.glob(C.LEAD_MODELLO), key=lambda p: p.stat().st_mtime, reverse=True)[0]
        file_csv = prepara_csv(origine)
    else:
        attuali = sorted(C.LEAD_CARTELLA.glob("*.csv"))
        if len(attuali) != 1:
            flash("Nella cartella del flusso deve esserci un solo CSV.", "errore")
            return redirect(url_for("home") + "#lead")
        file_csv = attuali[0]
    comando = [stato["knime"], "-nosplash", "-consoleLog", "-data", str(C.KNIME_SPAZIO_BATCH),
               "-application", "org.knime.product.KNIME_BATCH_APPLICATION",
               f"-workflowDir={C.LEAD_WORKFLOW}", "-reset", "-nosave"]
    try:
        avvia_lavoro("lead", comando, C.LEAD_CARTELLA, f"{file_csv.name} ({righe_csv(file_csv)} contatti)",
                     {"file": file_csv.name, "righe": righe_csv(file_csv)}, dopo=esito_knime)
    except (RuntimeError, OSError) as e:
        flash(f"Flusso non avviato: {e}", "errore")
        return redirect(url_for("home") + "#lead")
    return redirect(url_for("lavoro", chiave="lead"))


@app.route("/lead/knime", methods=["POST"])
def lead_apri_knime():
    subprocess.run(["open", "-a", knime_eseguibile().split("/Contents/")[0]] if knime_eseguibile() else ["true"],
                   check=False)
    return redirect(url_for("home") + "#lead")


@app.route("/lavoro/<chiave>")
def lavoro(chiave):
    if chiave not in NOMI_LAVORI:
        abort(404)
    lav = _lavori.get(chiave)
    u = ultimo(chiave)
    if not lav and not u:
        return redirect(url_for("home"))
    return render_template("lavoro.html", chiave=chiave, nome=NOMI_LAVORI[chiave], storico=leggi_storico().get(chiave, [])[:8])


@app.route("/api/lavoro/<chiave>")
def api_lavoro(chiave):
    if chiave not in NOMI_LAVORI:
        abort(404)
    lav = _lavori.get(chiave)
    u = ultimo(chiave)
    if lav:
        percorso, attivo = lav["log"], lav["proc"].poll() is None
        descrizione, inizio = lav["descrizione"], lav["inizio"].isoformat(timespec="seconds")
    elif u:
        percorso, attivo, descrizione, inizio = LOG / u["log"], False, u["descrizione"], u["quando"]
    else:
        return jsonify({"testo": "", "attivo": False})
    try:
        testo = percorso.read_text(errors="replace")
        testo = "\n".join(r for r in testo.splitlines() if not r.startswith(FINE))
    except OSError:
        testo = ""
    fine = None if attivo else (u if u and u.get("log") == percorso.name else None)
    return jsonify({"testo": testo[-40000:], "attivo": attivo, "descrizione": descrizione, "inizio": inizio,
                    "esito": fine})


@app.route("/lavoro/<chiave>/ferma", methods=["POST"])
def ferma(chiave):
    lav = in_corso(chiave)
    if lav:
        lav["proc"].terminate()
        flash("Lavoro interrotto.", "ok")
    return redirect(url_for("lavoro", chiave=chiave))


@app.route("/chiudi", methods=["POST"])
def chiudi():
    if any(in_corso(k) for k in NOMI_LAVORI):
        flash("C'è un lavoro in corso: aspetta che finisca o interrompilo.", "errore")
        return redirect(url_for("home"))
    threading.Timer(0.5, lambda: os._exit(0)).start()
    return render_template("chiuso.html")


def avvia():
    DATI.mkdir(exist_ok=True)
    indirizzo = f"http://127.0.0.1:{C.PORTA}/"
    if "--senza-browser" not in sys.argv:
        threading.Timer(1.0, lambda: webbrowser.open(indirizzo)).start()
    app.run(host="127.0.0.1", port=C.PORTA, debug=False, use_reloader=False, threaded=True)


if __name__ == "__main__":
    avvia()
