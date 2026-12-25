# Cruscotto

Una pagina sola, su questo Mac, per le applicazioni di Bruno:

- **Fatture** (Ing e Consept): da inviare, da incassare, scadute e note aperte di ciascun programma,
  con i pulsanti per avviarlo o aprirlo. I numeri arrivano da `/api/riepilogo` dei programmi (versione 1.11 o successiva).
- **Fatture dal portale AdE** per il commercialista: cosa è già stato scaricato del mese scorso, il download
  (lancia `download_fatture_completo.py` di `~/Desktop/ade_downloader` con le scelte già fatte; il login SPID
  resta a mano in Firefox) e lo zip del mese da allegare alla mail.
- **Lead ASCM in Brevo**: trova in Download il CSV «…_Consept-IT.csv», sposta quello vecchio in
  `~/apics_leads/archivio`, mette il nuovo nella cartella del flusso ed esegue il workflow KNIME senza finestra.

- **Presenze**: il foglio `presenze_<anno>.ods` come griglia (mese per mese, colori, commenti e link
  delle call del foglio). Si possono cambiare i codici m/p/g: il salvataggio lo fa LibreOffice senza finestra
  (`scrivi_ods.py`, con il Python di LibreOffice), così formule e formati restano intatti. Prima di salvare
  fa una copia in `_copie_cruscotto/` e rifiuta se il foglio è aperto in LibreOffice o è cambiato nel frattempo.
  Il pulsante «Sincronizza calendario» apre `Sincronizza calendario.command` nel Terminale.

Percorsi e porte stanno in `config_cruscotto.py`. Porta 5070.

## Installazione (una volta)

Doppio clic su `installa_mac.command`: installa Flask, crea l'app «Cruscotto» in Applicazioni e la mette nel Dock.
Al primo uso macOS chiede il permesso di accedere a Scrivania e Download: va dato, servono per lo script AdE e per il CSV dei lead.

## Uso

- Icona «Cruscotto» nel Dock. Se è già aperto, riapre solo la pagina.
- Download e caricamento lead girano in sottofondo: la pagina «registro» mostra l'avanzamento, con «Interrompi».
- KNIME deve essere **chiuso** quando si carica in Brevo (il flusso aperto risulta bloccato).
- «Chiudi» chiude il cruscotto; i programmi delle fatture restano aperti.

## Cosa resta sul Mac e non va su GitHub

`dati/`: storico delle esecuzioni (`storico.json`) e registri (`log/`).
