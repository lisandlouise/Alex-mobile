# Esecuzioni reali dei workflow - 2026-12-07 08:20 UTC

## Raccolta continua (coordinatore) (raccolta-continua.yml)
- esecuzioni totali lette: 27; schedulate: 9; manuali: 14
- schedulate nelle ultime 24 ore: 3
- minuti tra una partenza schedulata e la successiva: mediana 403, massimo 570
- esiti schedulate: {'cancelled': 8, 'success': 1}
- partenze per ora UTC nelle ultime 24 ore: 02:1 12:1 20:1
- ultime 12 schedulate (UTC, esito, minuti di durata):
  2026-12-04T17:13 cancelled 103
  2026-12-04T23:59 cancelled 280
  2026-12-05T06:20 cancelled 234
  2026-12-05T15:50 cancelled 335
  2026-12-05T22:31 cancelled 269
  2026-12-06T03:36 success 599
  2026-12-06T12:43 cancelled 52
  2026-12-06T20:59 cancelled 228
  2026-12-07T02:18 cancelled 244

## Diretta quote (manuale) (collect-diretta-nba.yml)
- esecuzioni totali lette: 56; schedulate: 8; manuali: 48
- schedulate nelle ultime 24 ore: 0
- minuti tra una partenza schedulata e la successiva: mediana 1083, massimo 2418
- esiti schedulate: {'failure': 2, 'success': 6}
- partenze per ora UTC nelle ultime 24 ore: 
- ultime 12 schedulate (UTC, esito, minuti di durata):
  2026-11-28T17:39 failure 0
  2026-11-29T17:58 failure 0
  2026-12-01T10:16 success 6
  2026-12-02T04:18 success 5
  2026-12-02T14:12 success 4
  2026-12-03T08:56 success 5
  2026-12-03T18:32 success 3
  2026-12-04T07:49 success 1

## Pinnacle (manuale) (collect-pinnapi.yml)
- esecuzioni totali lette: 2; schedulate: 1; manuali: 1
- schedulate nelle ultime 24 ore: 0
- esiti schedulate: {'success': 1}
- partenze per ora UTC nelle ultime 24 ore: 
- ultime 12 schedulate (UTC, esito, minuti di durata):
  2026-12-04T07:08 success 0

## ESPN (manuale/storico) (collect-espn.yml)
- esecuzioni totali lette: 1; schedulate: 0; manuali: 1
- schedulate nelle ultime 24 ore: 0
- esiti schedulate: {}
- partenze per ora UTC nelle ultime 24 ore: 
- ultime 12 schedulate (UTC, esito, minuti di durata):

## Freschezza dei dati (ultimo commit)
- Pinnacle (data/pinnapi): 2026-12-07 07:23 UTC, 57 minuti fa OK
- Infortuni ESPN (data/espn/infortuni): 2026-12-07 07:23 UTC, 57 minuti fa OK
- Box score recenti ESPN (data/espn/box_recenti): 2026-12-07 06:52 UTC, 88 minuti fa OK
- Box score storico ESPN (backfill) (data/espn/box): 2026-12-04 10:01 UTC, 4219 minuti fa
- Fotografie Diretta di tutti i book (data/diretta_nba/live): 2026-12-07 07:23 UTC, 57 minuti fa OK
- Archivio stagione corrente Diretta (data/diretta_nba/2026-27.json): 2026-12-07 06:22 UTC, 118 minuti fa OK
- Registro giocate finte (data/registro): 2026-12-04 23:33 UTC, 3407 minuti fa

## Fotografie Diretta (e` il test di affidabilita`)
- file 'live': 3, rilevazioni 135, book per rilevazione (media) 12.7, ultima rilevazione 2026-12-07 07:23 UTC
- partite iniziate nelle ultime 72 ore: 7
  Houston Rockets-Phoenix Suns: fotografie 17, ultima a 18 minuti dall'inizio, valore finale casa 1.24, ultima fotografia casa 1.23
  Utah Jazz-Milwaukee Bucks: fotografie 17, ultima a 6 minuti dall'inizio, valore finale casa 1.7, ultima fotografia casa 1.66
  New York Knicks-Washington Wizards: fotografie 17, ultima a 16 minuti dall'inizio, valore finale casa 1.26, ultima fotografia casa 1.26
  Cleveland Cavaliers-Orlando Magic: fotografie 17, ultima a 16 minuti dall'inizio, valore finale casa 1.91, ultima fotografia casa 1.91
  Oklahoma City Thunder-Los Angeles Lakers: fotografie 17, ultima a 15 minuti dall'inizio, valore finale casa 1.8, ultima fotografia casa 1.83
  Minnesota Timberwolves-Los Angeles Clippers: fotografie 16, ultima a 15 minuti dall'inizio, valore finale casa 1.45, ultima fotografia casa 1.45
  Denver Nuggets-Sacramento Kings: fotografie 17, ultima a 12 minuti dall'inizio, valore finale casa 1.11, ultima fotografia casa 1.1
- partite con ultima fotografia a 90 minuti o meno dall'inizio: 7 su 7
  valore finale uguale alla fotografia (+-0.01): 5; piu' alto: 1; piu' basso: 1; differenza assoluta media 0.013
- partite nelle prossime 24 ore: 4; con almeno una fotografia: 4

## File non previsti (da valutare per la cancellazione)
- fuori da data/: .github/workflows/confronto-fonti.yml, .github/workflows/pacchetto.yml, .github/workflows/pulizia.yml, confronto_fonti.py, pacchetto.py, pulizia.py
- cartelle in data/ (file): data/diretta_nba 13, data/espn 58, data/inventario 3, data/oddspapi 182, data/pinnapi 8, data/registro 2, data/verifica_fonti 9
- dimensione per cartella (MB): data/espn/box 51.2, data/oddspapi 14.8, data/diretta_nba/flat.csv 12.0, data/diretta_nba/2025-26.json 8.7, data/diretta_nba/2024-25.json 7.2, data/diretta_nba/2023-24.json 5.7, data/diretta_nba/2022-23.json 5.2, data/diretta_nba/2021-22.json 4.6, data/diretta_nba/2026-27.json 2.6, data/pinnapi 0.7, data/espn/box_recenti 0.2, data/espn/infortuni 0.2
- cronologia git: count: 0; size: 0 bytes; in-pack: 2745; packs: 1; size-pack: 32.58 MiB; prune-packable: 0; garbage: 0; size-garbage: 0 bytes; 
- file tracciati 298, dimensione totale 113.6 MB
