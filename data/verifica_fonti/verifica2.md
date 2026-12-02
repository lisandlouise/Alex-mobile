# Verifica fonti 2 - 2026-12-02 11:55 UTC
## 4. Codici mercato (/markets, sportId 11): HTTP 200, 8892 definizioni
- Over Under (incl. overtime)             600 id (es. 116: periodo result, tipo totals, linea 100.5, esiti 2)
- Handicap (incl. overtime)               361 id (es. 11356: periodo result, tipo spreads, linea -25.0, esiti 2)
- Over Under Team 1 (incl. overtime)      360 id (es. 111318: periodo result, tipo teamtotals-team1, linea 40.5, esiti 2)
- Over Under Team 2 (incl. overtime)      360 id (es. 111498: periodo result, tipo teamtotals-team2, linea 40.5, esiti 2)
- Over Under First Half                   340 id (es. 11958: periodo p1+p2, tipo totals, linea 40.5, esiti 2)
- Over Under Second Half                  340 id (es. 111138: periodo p3+p4, tipo totals, linea 40.5, esiti 2)
- Over Under Second Half (incl. overtime  340 id (es. 113680: periodo p3+p4+overtime, tipo totals, linea 40.5, esiti 2)
- Handicap First Half                     261 id (es. 118200: periodo p1+p2, tipo spreads, linea -50.0, esiti 2)
- Handicap Second Half (incl. overtime)   261 id (es. 118602: periodo p3+p4+overtime, tipo spreads, linea -50.0, esiti 2)
- Handicap Second Half                    261 id (es. 1115972: periodo p3+p4, tipo spreads, linea -65.0, esiti 2)
- Over Under Team 1 First Half            240 id (es. 114040: periodo p1+p2, tipo teamtotals-team1, linea 0.5, esiti 2)
- Over Under Team 2 First Half            240 id (es. 114440: periodo p1+p2, tipo teamtotals-team2, linea 0.5, esiti 2)
- Over Under Team 1 Second Half (incl. o  240 id (es. 114840: periodo p3+p4+overtime, tipo teamtotals-team1, linea 0.5, esiti 2)
- Over Under Team 2 Second Half (incl. o  240 id (es. 115240: periodo p3+p4+overtime, tipo teamtotals-team2, linea 0.5, esiti 2)
  codice 111 = Winner (incl. overtime) | periodo result | tipo moneyline | linea 0.0 | esiti 2 [(111, '1'), (112, '2')]
  codice 112 = non trovato
  codice 113 = Regular Time Result | periodo fulltime | tipo 1x2 | linea 0.0 | esiti 3 [(114, 'X'), (113, '1'), (115, '2')]
  codice 11344 = First Half Winner | periodo p1+p2 | tipo moneyline | linea 0.0 | esiti 2 [(11345, '2'), (11344, '1')]
  codice 111460 = Over Under Team 1 (incl. overtime) | periodo result | tipo teamtotals-team1 | linea 111.5 | esiti 2 [(111460, 'Over'), (111461, 'Under')]
## Partite NBA 2026-10-30..2026-12-01: HTTP 200, 230
## 1. Profondita' dello storico (/historical-odds, bookmaker pinnacle)
-  3 giorni fa (2.6 giorni, Cleveland Cavaliers - Miami Heat): HTTP 200, 970 serie, 52363 righe, primo orario 2026-11-29T00:57:47.187Z
-  7 giorni fa (7.4 giorni, Denver Nuggets - Dallas Mavericks): HTTP 200, 1134 serie, 71429 righe, primo orario 2026-11-24T01:59:22.997Z
- 14 giorni fa (14.3 giorni, Los Angeles Lakers - Charlotte Hornets): HTTP 200, 990 serie, 62840 righe, primo orario 2026-11-17T02:42:25.961Z
- 30 giorni fa (30.4 giorni, Los Angeles Lakers - Toronto Raptors): HTTP 200, 1024 serie, 53019 righe, primo orario 2026-11-01T01:03:06.443Z
## 2. Limite richieste
- intestazioni di risposta utili: nessuna (la quota restante non e' nelle intestazioni)
- il tetto di 45 era un limite del mio script (MAX_CALLS), non di OddsPapi
- documentazione: piano gratuito 250 richieste AL MESE (blog OddsPapi); cooldown 5 s su /historical-odds, 1 s su /markets
## 3. Prima e dopo l'inizio (partita piu' recente conclusa)
- Detroit Pistons - Denver Nuggets, inizio 2026-12-01 00:00 UTC, id id1100013273719800
- slug Betfair nel catalogo: betfair-ex, betfair.es, betfair.it, fair999-ex, orbitx, piwi247-ex, sharpxch
- chiamata [pinnacle,bet365.it,sisal.it]: HTTP 200
- chiamata [goldbet.it,eurobet.it,betfair-ex]: HTTP 400 | {"error":{"message":"Invalid bookmaker/outcome combination.","code":"INVALID_PARAMETER","details":"When using 'betfair-ex', you must provide only one 
slug | mercato | n.linee | PRIMA: righe, primo, ultimo (ore dall'inizio) | DOPO: righe, primo, ultimo
outcomes | AH | 69 | 1572, -18.2, -0.0 | 2907, 0.0, 2.4
outcomes | ML | 1 | 17, -17.6, -0.2 | 0, -, -
outcomes | OU | 89 | 1093, -18.2, -0.0 | 2888, 0.0, 2.3
pinnacle | ML | assente
pinnacle | OU | assente
pinnacle | AH | assente
bet365.it | ML | assente
bet365.it | OU | assente
bet365.it | AH | assente
sisal.it | ML | assente
sisal.it | OU | assente
sisal.it | AH | assente
goldbet.it | ML | assente
goldbet.it | OU | assente
goldbet.it | AH | assente
eurobet.it | ML | assente
eurobet.it | OU | assente
eurobet.it | AH | assente
betfair-ex | ML | assente
betfair-ex | OU | assente
betfair-ex | AH | assente
- limite: campo 'limit' delle righe = limite di puntata pubblicato dal bookmaker, se lo pubblica (FAQ OddsPapi)
Richieste usate: 9