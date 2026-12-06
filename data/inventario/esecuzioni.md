# Esecuzioni reali dei workflow - 2026-12-06 16:13 UTC

## Raccolta continua (coordinatore) (raccolta-continua.yml)
- esecuzioni totali lette: 22; schedulate: 7; manuali: 11
- schedulate nelle ultime 24 ore: 3
- minuti tra una partenza schedulata e la successiva: mediana 403, massimo 570
- esiti schedulate: {'cancelled': 6, 'success': 1}
- partenze per ora UTC nelle ultime 24 ore: 03:1 12:1 22:1
- ultime 12 schedulate (UTC, esito, minuti di durata):
  2026-12-04T17:13 cancelled 103
  2026-12-04T23:59 cancelled 280
  2026-12-05T06:20 cancelled 234
  2026-12-05T15:50 cancelled 335
  2026-12-05T22:31 cancelled 269
  2026-12-06T03:36 success 599
  2026-12-06T12:43 cancelled 52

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
- Pinnacle (data/pinnapi): 2026-12-06 16:06 UTC, 7 minuti fa OK
- Infortuni ESPN (data/espn/infortuni): 2026-12-06 16:06 UTC, 7 minuti fa OK
- Box score recenti ESPN (data/espn/box_recenti): 2026-12-06 06:02 UTC, 611 minuti fa OK
- Box score storico ESPN (backfill) (data/espn/box): 2026-12-04 10:01 UTC, 3252 minuti fa
- Fotografie Diretta di tutti i book (data/diretta_nba/live): 2026-12-06 16:06 UTC, 7 minuti fa OK
- Archivio stagione corrente Diretta (data/diretta_nba/2026-27.json): 2026-12-06 15:36 UTC, 38 minuti fa OK
- Registro giocate finte (data/registro): 2026-12-04 23:33 UTC, 2440 minuti fa

## Fotografie Diretta (e` il test di affidabilita`)
- file 'live': 2, rilevazioni 58, book per rilevazione (media) 11.5, ultima rilevazione 2026-12-06 15:37 UTC
- partite iniziate nelle ultime 72 ore: 3
  Miami Heat-Washington Wizards: fotografie 2, ultima a 354 minuti dall'inizio, valore finale casa 1.23, ultima fotografia casa 1.21
  Chicago Bulls-Cleveland Cavaliers: fotografie 2, ultima a 384 minuti dall'inizio, valore finale casa 2.53, ultima fotografia casa 2.38
  Portland Trail Blazers-Utah Jazz: fotografie 2, ultima a 504 minuti dall'inizio, valore finale casa 1.23, ultima fotografia casa 1.23
- partite con ultima fotografia a 90 minuti o meno dall'inizio: 0 su 3
- partite nelle prossime 24 ore: 7; con almeno una fotografia: 7

## File non previsti (da valutare per la cancellazione)
- fuori da data/: .github/workflows/confronto-fonti.yml, .github/workflows/pacchetto.yml, .github/workflows/pulizia.yml, confronto_fonti.py, pacchetto.py, pulizia.py
- cartelle in data/ (file): data/diretta_nba 12, data/espn 58, data/inventario 3, data/oddspapi 182, data/pinnapi 7, data/registro 2, data/verifica_fonti 9
- dimensione per cartella (MB): data/espn/box 51.2, data/oddspapi 14.8, data/diretta_nba/flat.csv 12.0, data/diretta_nba/2025-26.json 8.7, data/diretta_nba/2024-25.json 7.2, data/diretta_nba/2023-24.json 5.7, data/diretta_nba/2022-23.json 5.2, data/diretta_nba/2021-22.json 4.6, data/diretta_nba/2026-27.json 2.5, data/pinnapi 0.4, data/espn/box_recenti 0.2, data/espn/infortuni 0.2
- cronologia git: count: 0; size: 0 bytes; in-pack: 2289; packs: 1; size-pack: 35.89 MiB; prune-packable: 0; garbage: 0; size-garbage: 0 bytes; 
- file tracciati 296, dimensione totale 113.1 MB
