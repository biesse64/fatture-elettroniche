# Modifiche

## 1.11 — 24 dicembre 2026

- Tutti i programmi: pagina interna `/api/riepilogo` (da inviare, da incassare, scadute, note aperte) letta dal
  cruscotto.
- Nuovo `cruscotto/` (versione 0.1): una pagina per fatture Ing e Consept, download AdE per il commercialista e
  caricamento dei lead ASCM in Brevo con KNIME. Si installa a parte con `cruscotto/installa_mac.command`.

## 1.10 — 24 dicembre 2026

- Da inviare e Da incassare: il totale dei documenti spuntati mostra anche «di cui IVA». In Da inviare è
  l'IVA intera dei documenti; in Da incassare è la quota IVA di quanto resta da incassare (in proporzione,
  se ci sono acconti o note di credito). Non compare quando l'IVA è zero (avvocato forfettario, esteri).

## 1.9 — 24 dicembre 2026

- Da inviare (tutti e tre i programmi): totale dei documenti in elenco (per Ing anche il netto da incassare,
  tolte le ritenute) e spunte per sommare solo quelli scelti, come in Da incassare. Le note di credito si
  sottraggono. La scelta resta ricordata su questo Mac, separata da quella di Da incassare.

## 1.8 — 24 dicembre 2026

- Ing e avvocato: condizioni di pagamento (a vista, 30/60/90 gg d.f., 30/60/90 gg d.f. fine mese,
  fine mese). Si sceglie nella fattura e come predefinita nella scheda cliente (proposta quando scegli il
  cliente). La scadenza calcolata va nell'XML (DataScadenzaPagamento), nel PDF («Bonifico 30 gg d.f. fine
  mese – scadenza …») e in Da incassare («scade il / scaduta il»). Fatture esistenti e senza scelta: a vista,
  come prima. Nuove colonne `pagamento` in documenti e clienti, create da sole.

## 1.7.1 — 14 dicembre 2026

- Avvocato: le anticipazioni restano N2.2 «Fuori campo IVA» anche dal 2027. N1 (art. 15 / art. 29 TU IVA)
  richiede spese documentate a nome del cliente, mentre lo studio paga il contributo unificato dal proprio
  conto. La possibilità resta nel programma (ANTICIPAZIONI_DAL_2027 nel profilo), disattivata.

## 1.7 — 14 dicembre 2026

- Avvocato: dalle fatture datate 01/01/2027 le anticipazioni in nome e per conto del cliente (contributo
  unificato, marche, notifiche, diritti di copia) passano da N2.2 «Fuori campo IVA» a N1 «Escluse ex
  art. 29 c. 1 lett. c) D.Lgs. 10/2026» (ex art. 15 DPR 633/72). Restano fuori dalla Cassa e contano per
  la soglia del bollo come prima. Fatture fino al 31/12/2026 invariate. Nuova voce di profilo
  ANTICIPAZIONI_DAL_2027.

## 1.6 — 14 dicembre 2026

Regime forfettario dal 2027 (D.Lgs. 19 giugno 2026, n. 117, artt. 232-243, che abroga i commi 54-89
dell'art. 1 L. 190/2014). Per i documenti datati dal 01/01/2027:
- riferimento delle righe N2.2 (XML e PDF): «Art. 234 c. 1 lett. a) D.Lgs. 117/2026 Reg. forfettario»
  al posto di «Art.1 c.54-89 L.190/2014 Reg. forfettario»;
- frase sulla ritenuta nel PDF: «… ai sensi dell'art. 235, comma 4, del D.Lgs. 117/2026».
Natura N2.2, regime RF19 e bollo invariati, come nelle specifiche tecniche 1.10 dell'Agenzia.
Correzione della 1.2, che lasciava il riferimento alla L. 190/2014 anche per il 2027.

## 1.5.1 — 13 dicembre 2026

- Note fatte: tolta la riga sull'oggetto, che compariva solo sulle note con oggetto e sembrava una
  cancellazione. Tutte le note fatte appaiono ora uguali: in grigio, con «fatta il …».

## 1.5 — 12 dicembre 2026

- Bozze con data in un altro anno (es. fatture di gennaio 2027 preparate a dicembre): cambiando la data,
  il numero proposto passa a quello del nuovo anno (1/2027…). Un numero scritto a mano resta com'è.
- Una fattura con data futura non si genera: lo SDI scarta le fatture con data successiva all'invio.
  Resta in bozza fino a quel giorno, con un messaggio che lo spiega.

## 1.4 — 12 dicembre 2026

- Nuova pagina «Home», che si apre all'avvio: riquadri con da inviare, in attesa di esito SDI, da
  incassare, avvisi aperti e fatturato dell'anno (ciascuno porta alla vista di Documenti), ultimi documenti.
- Note e appunti: data, cliente, oggetto e testo, tutti facoltativi tranne almeno uno tra oggetto e testo.
  Si segnano come fatte (nascoste, si possono rivedere e riaprire), si modificano e si eliminano.
  Le note di un cliente compaiono anche nella sua scheda. Nuova tabella `note` nell'archivio, creata da sola.

## 1.3 — 1 dicembre 2026

- Nuova pagina «Riepilogo IVA» (Consept e Ing; non per il forfettario): fatture e note di credito
  generate o inviate in un periodo (mese, trimestre, anno o date a scelta), riepilogo per aliquota e
  natura come nell'XML, IVA a debito. Ogni documento ha una spunta: togliendola il riepilogo si
  ricalcola. Note di credito in negativo; bozze, scartate e avvisi esclusi.
- Verificato sull'archivio Consept: per tutti i 420 documenti emessi il riepilogo coincide con i totali
  registrati.

## 1.2 — 29 novembre 2026

Testo unico IVA (D.Lgs. 19 gennaio 2026, n. 10), in vigore dal 1° gennaio 2027.
- Il riferimento normativo in fattura (XML e PDF) dipende dalla data del documento: fino al 31/12/2026
  i riferimenti al DPR 633/72, dal 01/01/2027 quelli del Testo unico. Vale anche per le note di credito.
- Corrispondenze applicate: art. 8 c.1 lett. a/b/c -> art. 45 c.1 lett. a/b/d; art. 7-ter -> art. 17;
  art. 15 -> art. 29 c.1 lett. c. Codici Natura, Tipo documento e Regime fiscale invariati.
- Consept: in Codici IVA un secondo riferimento «dal 01/01/2027», modificabile, proposto in automatico
  per N8a, N8b, N8c, NS7x, NS7UE, X15. Per gli altri codici che citano DPR 633/72, DL 331/93 o DL 41/95
  va scritto a mano: una fattura 2027 che li usa non si genera finché manca.
- Ing: «Escluse ex art. 15» diventa «art. 29 c. 1 lett. c)» per le fatture 2027.
- Avvocato: nessun cambiamento (forfettario: art. 1 c. 54-89 L. 190/2014, richiamato dall'art. 157 del
  Testo unico; anticipazioni «Fuori campo IVA»).

## 1.1 — 19 novembre 2026

- Da incassare: casella di spunta su ogni fattura (e in intestazione per selezionarle tutte) con il
  totale delle sole fatture scelte, per stimare gli incassi vicini. La scelta resta ricordata sul Mac
  anche dopo aver registrato un saldo; le fatture saldate escono dall'elenco da sole.

## 1.0 — 6 novembre 2026

Prima versione nel repository: il codice in uso sui Mac a questa data.

Funzioni principali presenti:
- fatture e note di credito FatturaPA, controlli fiscali, validazione XSD, copia PDF di cortesia;
- invio allo SDI via PEC con lettura degli esiti; primo invio a sdi01 e indirizzo dedicato
  appreso dalla prima ricevuta; invio multiplo;
- «Consegnata (cassetto fiscale)» per le ricevute di impossibilità di recapito (privati, esteri);
- numeri fuori sequenza (66/A, 66 bis) con avviso sulle date;
- PDF anche per le fatture importate (ricostruito dall'XML originale);
- totali dell'anno in Documenti, con base del contributo e, per Ing, netto dopo le ritenute;
- Ing: ritenuta disattivabile per i privati, voci di vendita beni/software (IVA 22%, senza
  Inarcassa né ritenuta);
- XML e PDF in `dati/uscita/<anno>/<mm-mese>/`; i file spostati a mano vengono ritrovati per nome;
- grassetto ed elenchi puntati nelle descrizioni e nelle note (solo nel PDF; allo SDI testo semplice);
- import da Easyfatt (DefXml, Excel) e dai file XML; reimport di una fattura inviata (`--inviata`);
- Consept: codici IVA, pagamenti, più banche, fatture in USD, bozze dal foglio presenze.
