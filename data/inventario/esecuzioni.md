# Esecuzioni reali dei workflow - 2026-12-04 23:14 UTC

## Raccolta continua (coordinatore) (raccolta-continua.yml)
- esecuzioni totali lette: 9; schedulate: 1; manuali: 4
- schedulate nelle ultime 24 ore: 1
- esiti schedulate: {'cancelled': 1}
- partenze per ora UTC nelle ultime 24 ore: 17:1
- ultime 12 schedulate (UTC, esito, minuti di durata):
  2026-12-04T17:13 cancelled 103

## Diretta quote (manuale) (collect-diretta-nba.yml)
- esecuzioni totali lette: 56; schedulate: 8; manuali: 48
- schedulate nelle ultime 24 ore: 1
- minuti tra una partenza schedulata e la successiva: mediana 1083, massimo 2418
- esiti schedulate: {'failure': 2, 'success': 6}
- partenze per ora UTC nelle ultime 24 ore: 07:1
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
- schedulate nelle ultime 24 ore: 1
- esiti schedulate: {'success': 1}
- partenze per ora UTC nelle ultime 24 ore: 07:1
- ultime 12 schedulate (UTC, esito, minuti di durata):
  2026-12-04T07:08 success 0

## ESPN (manuale/storico) (collect-espn.yml)
- esecuzioni totali lette: 1; schedulate: 0; manuali: 1
- schedulate nelle ultime 24 ore: 0
- esiti schedulate: {}
- partenze per ora UTC nelle ultime 24 ore: 
- ultime 12 schedulate (UTC, esito, minuti di durata):

## Freschezza dei dati (ultimo commit)
- Pinnacle (data/pinnapi): 2026-12-04 22:58 UTC, 16 minuti fa OK
- Infortuni ESPN (data/espn/infortuni): 2026-12-04 22:58 UTC, 16 minuti fa OK
- Box score recenti ESPN (data/espn/box_recenti): 2026-12-04 08:57 UTC, 857 minuti fa DA CONTROLLARE (oltre 720 min)
- Box score storico ESPN (backfill) (data/espn/box): 2026-12-04 10:01 UTC, 793 minuti fa
- Fotografie Diretta di tutti i book (data/diretta_nba/live): nessun commit
- Archivio stagione corrente Diretta (data/diretta_nba/2026-27.json): 2026-12-04 22:57 UTC, 17 minuti fa OK
- Registro giocate finte (data/registro): 2026-12-04 23:03 UTC, 11 minuti fa

## File non previsti (da valutare per la cancellazione)
- fuori da data/: .github/workflows/confronto-fonti.yml, .github/workflows/pacchetto.yml, .github/workflows/pulizia.yml, .github/workflows/verifica-nba.yml, .github/workflows/verifica-nba2.yml, confronto_fonti.py, pacchetto.py, pulizia.py, verifica_nba.py, verifica_nba2.py
- cartelle in data/ (file): data/diretta_nba 10, data/espn 58, data/inventario 3, data/oddspapi 182, data/pinnapi 5, data/registro 1, data/verifica_fonti 9
- file tracciati 295, dimensione totale 112.8 MB
