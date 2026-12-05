# Esecuzioni reali dei workflow - 2026-12-05 08:16 UTC

## Raccolta continua (coordinatore) (raccolta-continua.yml)
- esecuzioni totali lette: 12; schedulate: 3; manuali: 5
- schedulate nelle ultime 24 ore: 3
- minuti tra una partenza schedulata e la successiva: mediana 393, massimo 405
- esiti schedulate: {'cancelled': 2, 'pending': 1}
- partenze per ora UTC nelle ultime 24 ore: 06:1 17:1 23:1
- ultime 12 schedulate (UTC, esito, minuti di durata):
  2026-12-04T17:13 cancelled 103
  2026-12-04T23:59 cancelled 280
  2026-12-05T06:20 pending 0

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
- Pinnacle (data/pinnapi): 2026-12-05 08:10 UTC, 6 minuti fa OK
- Infortuni ESPN (data/espn/infortuni): 2026-12-05 07:39 UTC, 37 minuti fa OK
- Box score recenti ESPN (data/espn/box_recenti): 2026-12-05 07:39 UTC, 37 minuti fa OK
- Box score storico ESPN (backfill) (data/espn/box): 2026-12-04 10:01 UTC, 1335 minuti fa
- Fotografie Diretta di tutti i book (data/diretta_nba/live): nessun commit
- Archivio stagione corrente Diretta (data/diretta_nba/2026-27.json): 2026-12-05 06:38 UTC, 98 minuti fa OK
- Registro giocate finte (data/registro): 2026-12-04 23:33 UTC, 523 minuti fa

## File non previsti (da valutare per la cancellazione)
- fuori da data/: .github/workflows/confronto-fonti.yml, .github/workflows/pacchetto.yml, .github/workflows/pulizia.yml, confronto_fonti.py, pacchetto.py, pulizia.py
- cartelle in data/ (file): data/diretta_nba 10, data/espn 58, data/inventario 3, data/oddspapi 182, data/pinnapi 6, data/registro 2, data/verifica_fonti 9
- dimensione per cartella (MB): data/espn/box 51.2, data/oddspapi 14.8, data/diretta_nba/flat.csv 12.0, data/diretta_nba/2025-26.json 8.7, data/diretta_nba/2024-25.json 7.2, data/diretta_nba/2023-24.json 5.7, data/diretta_nba/2022-23.json 5.2, data/diretta_nba/2021-22.json 4.6, data/diretta_nba/2026-27.json 2.5, data/espn/box_recenti 0.2, data/pinnapi 0.2, data/espn/infortuni 0.2
- cronologia git: count: 0; size: 0 bytes; in-pack: 1636; packs: 1; size-pack: 32.69 MiB; prune-packable: 0; garbage: 0; size-garbage: 0 bytes; 
- file tracciati 293, dimensione totale 112.8 MB
