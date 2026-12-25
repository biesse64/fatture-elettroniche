"""Impostazioni del cruscotto: percorsi e porte. Si cambia solo qui."""
from pathlib import Path

NOME_APP = "Cruscotto"                 # nome dell'icona nel Dock
PORTA = 5070                           # fatture: Studio Legale 5077, Ing 5078, Consept 5079

CASA = Path.home()
FATTURE_BASE = CASA / "Library/CloudStorage/OneDrive-consept(2)/fatture_consept"

# a) programmi delle fatture: il cruscotto legge /api/riepilogo e li avvia con avvia_sfondo.sh
FATTURE = [
    {"chiave": "ing", "nome": "Fatture Ing", "porta": 5078, "cartella": FATTURE_BASE / "fatture_ing"},
    {"chiave": "consept", "nome": "Fatture Consept", "porta": 5079, "cartella": FATTURE_BASE / "consept_web"},
]

# b) download dal portale Fatture e Corrispettivi (script di ade-downloader)
ADE_CARTELLA = CASA / "Desktop/ade_downloader"
ADE_SCRIPT = "download_fatture_completo.py"
ADE_PYTHON = "/Library/Frameworks/Python.framework/Versions/3.13/bin/python3"   # come avvia.sh
ADE_SOGGETTI = [                       # (cartella in fatture_ade, nome, P.IVA da incaricato o "")
    ("mestesso", "Ing. Stefanutti (me stesso)", ""),
    ("04089410288", "Consept S.a.s. (incaricato)", "04089410288"),
]
ADE_PROMEMORIA_GIORNO = 5              # dal giorno 5 il riquadro avvisa se il mese scorso manca
ADE_ZIP = ADE_CARTELLA / "per_commercialista"

# c) lead ASCM/APICS del lunedì verso Brevo (workflow KNIME)
LEAD_DOWNLOAD = CASA / "Downloads"
LEAD_MODELLO = "*_Consept-IT*.csv"     # es. 2026-12-21_Consept-IT.csv (anche "... (1).csv")
LEAD_CARTELLA = CASA / "apics_leads"   # il CSV Reader legge tutti i file di questa cartella
LEAD_ARCHIVIO = LEAD_CARTELLA / "archivio"   # sottocartella: il CSV Reader non la legge
LEAD_WORKFLOW = CASA / "knime-workspace/APICS_LEADS/KNIME_project_workflow_APICS_leads"
KNIME_ESEGUIBILI = ["/Applications/KNIME*.app/Contents/MacOS/knime",
                    str(CASA / "Applications/KNIME*.app/Contents/MacOS/knime")]
KNIME_SPAZIO_BATCH = CASA / ".cruscotto-knime-batch"   # spazio di lavoro separato da quello di KNIME aperto

# d) foglio presenze (LibreOffice) e sincronizzazione con Google Calendar
PRESENZE_CARTELLA = Path("/System/Volumes/Data/clienti/calendario_new")
PRESENZE_FILE = "presenze_{anno}.ods"
PRESENZE_COPIE = PRESENZE_CARTELLA / "_copie_cruscotto"   # copia del foglio prima di ogni salvataggio
PRESENZE_SINCRONIZZA = "Sincronizza calendario.command"   # anteprima e conferma, nel Terminale
LIBREOFFICE_APP = "/Applications/LibreOffice.app"
