# Esecuzioni reali dei workflow - 2026-12-09 08:48 UTC

## Raccolta continua (coordinatore) (raccolta-continua.yml)
- esecuzioni totali lette: 41; schedulate: 14; manuali: 23
- schedulate nelle ultime 24 ore: 3
- minuti tra una partenza schedulata e la successiva: mediana 513, massimo 786
- esiti schedulate: {'cancelled': 13, 'success': 1}
- partenze per ora UTC nelle ultime 24 ore: 07:1 11:1 22:1
- ultime 12 schedulate (UTC, esito, minuti di durata):
  2026-12-05T06:20 cancelled 234
  2026-12-05T15:50 cancelled 335
  2026-12-05T22:31 cancelled 269
  2026-12-06T03:36 success 599
  2026-12-06T12:43 cancelled 52
  2026-12-06T20:59 cancelled 228
  2026-12-07T02:18 cancelled 244
  2026-12-07T11:49 cancelled 8
  2026-12-08T00:56 cancelled 229
  2026-12-08T11:31 cancelled 265
  2026-12-08T22:45 cancelled 263
  2026-12-09T07:18 cancelled 86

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
- esecuzioni totali lette: 3; schedulate: 0; manuali: 3
- schedulate nelle ultime 24 ore: 0
- esiti schedulate: {}
- partenze per ora UTC nelle ultime 24 ore: 
- ultime 12 schedulate (UTC, esito, minuti di durata):

## Freschezza dei dati (ultimo commit)
- Pinnacle (data/pinnapi): 2026-12-09 08:11 UTC, 38 minuti fa OK
- Infortuni ESPN (data/espn/infortuni): 2026-12-09 08:11 UTC, 38 minuti fa OK
- Box score recenti ESPN (data/espn/box_recenti): 2026-12-09 06:10 UTC, 158 minuti fa OK
- Box score storico ESPN (backfill) (data/espn/box): 2026-12-07 08:30 UTC, 2898 minuti fa
- Fotografie Diretta di tutti i book (data/diretta_nba/live): 2026-12-09 07:09 UTC, 100 minuti fa OK
- Archivio stagione corrente Diretta (data/diretta_nba/2026-27.json): 2026-12-09 08:44 UTC, 5 minuti fa OK
- Registro giocate finte (e totale con assenze) (data/registro): 2026-12-08 02:40 UTC, 1808 minuti fa
- Liste props punti (data/props/liste): 2026-12-08 22:59 UTC, 589 minuti fa

## Fotografie Diretta (e` il test di affidabilita`)
- file 'live': 5, rilevazioni 193, book per rilevazione (media) 13.0, ultima rilevazione 2026-12-09 07:01 UTC
- partite iniziate nelle ultime 72 ore: 11
  Houston Rockets-Phoenix Suns: fotografie 17, ultima a 18 minuti dall'inizio, valore finale casa 1.24, ultima fotografia casa 1.23
  Utah Jazz-Milwaukee Bucks: fotografie 17, ultima a 6 minuti dall'inizio, valore finale casa 1.7, ultima fotografia casa 1.66
  New York Knicks-Washington Wizards: fotografie 17, ultima a 16 minuti dall'inizio, valore finale casa 1.26, ultima fotografia casa 1.26
  Cleveland Cavaliers-Orlando Magic: fotografie 17, ultima a 16 minuti dall'inizio, valore finale casa 1.91, ultima fotografia casa 1.91
  Oklahoma City Thunder-Los Angeles Lakers: fotografie 17, ultima a 15 minuti dall'inizio, valore finale casa 1.8, ultima fotografia casa 1.83
  Minnesota Timberwolves-Los Angeles Clippers: fotografie 16, ultima a 15 minuti dall'inizio, valore finale casa 1.45, ultima fotografia casa 1.45
  Denver Nuggets-Sacramento Kings: fotografie 17, ultima a 12 minuti dall'inizio, valore finale casa 1.11, ultima fotografia casa 1.1
  Indiana Pacers-Miami Heat: fotografie 17, ultima a 9 minuti dall'inizio, valore finale casa 1.61, ultima fotografia casa 1.59
  Toronto Raptors-Charlotte Hornets: fotografie 17, ultima a 19 minuti dall'inizio, valore finale casa 1.43, ultima fotografia casa 1.43
  Chicago Bulls-Brooklyn Nets: fotografie 17, ultima a 18 minuti dall'inizio, valore finale casa 1.83, ultima fotografia casa 1.81
  New Orleans Pelicans-Golden State Warriors: fotografie 17, ultima a 18 minuti dall'inizio, valore finale casa 2.23, ultima fotografia casa 2.19
- partite con ultima fotografia a 90 minuti o meno dall'inizio: 11 su 11
  valore finale uguale alla fotografia (+-0.01): 6; piu' alto: 4; piu' basso: 1; differenza assoluta media 0.015
- partite nelle prossime 24 ore: 0; con almeno una fotografia: 0

## File non previsti (da valutare per la cancellazione)
- fuori da data/: .github/workflows/confronto-fonti.yml, .github/workflows/pacchetto.yml, .github/workflows/pulizia.yml, bot/bot_props.py, confronto_fonti.py, pacchetto.py, pulizia.py
- cartelle in data/ (file): data/diretta_nba 15, data/espn 108, data/inventario 4, data/oddspapi 182, data/pinnapi 10, data/props 21, data/registro 4, data/verifica_fonti 9
- dimensione per cartella (MB): data/espn/box 51.2, data/oddspapi 14.8, data/diretta_nba/flat.csv 12.0, data/diretta_nba/2025-26.json 8.7, data/diretta_nba/2024-25.json 7.2, data/diretta_nba/2023-24.json 5.7, data/diretta_nba/2022-23.json 5.2, data/diretta_nba/2021-22.json 4.6, data/espn/pacchetto_analisi.zip 3.8, data/espn/assenze 2.7, data/diretta_nba/2026-27.json 2.7, data/props 1.7
- cronologia git: count: 0; size: 0 bytes; in-pack: 4409; packs: 1; size-pack: 53.09 MiB; prune-packable: 0; garbage: 0; size-garbage: 0 bytes; 
- file tracciati 385, dimensione totale 122.6 MB
