# OddsPapi probe - 2026-12-02 13:47 UTC
- /markets: HTTP 200, 8892 definizioni basket
- /fixtures 2026-11-27..2026-12-02: HTTP 200, 35 partite
- partita Philadelphia 76ers - Memphis Grizzlies, inizio 2026-12-02 00:00 UTC, id id1100013273719814
- /historical-odds [pinnacle,bet365.it,sisal.it] senza filtro 'active': HTTP 200
- chiavi di primo livello: ['fixtureId', 'bookmakers']
- bookmaker trovati dal parser: bet365.it, pinnacle, sisal.it

bookmaker | mercato | linee | PRIMA: righe (attive), primo, ultimo [ore da inizio] | DOPO: righe, primo, ultimo | righe sospese
bet365.it | AH | 15 | 48 (28), -18.9, -0.0 | 1186, 0.0, 3.0 | 490
bet365.it | H1_AH | 15 | 42 (30), -11.0, -0.0 | 502, 0.0, 3.0 | 214
bet365.it | H1_OU | 28 | 369 (295), -11.0, -0.0 | 6084, 0.0, 3.0 | 1748
bet365.it | ML | 1 | 28 (26), -18.9, -0.0 | 711, 0.0, 3.0 | 14
bet365.it | OU | 64 | 646 (586), -18.9, -0.0 | 18880, 0.0, 3.0 | 6590
pinnacle | AH | 36 | 2976 (2882), -21.9, -0.0 | 14400, 0.0, 2.2 | 1846
pinnacle | H1_AH | 38 | 1208 (1152), -10.2, -0.0 | 6338, 0.0, 0.9 | 846
pinnacle | H1_OU | 20 | 652 (624), -10.2, -0.0 | 3420, 0.0, 0.9 | 498
pinnacle | ML | 1 | 230 (222), -21.9, -0.0 | 1284, 0.0, 2.3 | 108
pinnacle | OU | 49 | 2448 (2354), -21.9, -0.0 | 15050, 0.0, 2.2 | 2330
sisal.it | AH | 49 | 1041 (838), -16.4, -0.2 | 87, 2.4, 2.4 | 290
sisal.it | H1_AH | 2 | 28 (20), -16.4, -0.3 | 2, 2.4, 2.4 | 10
sisal.it | H1_OU | 38 | 605 (457), -16.4, -0.2 | 72, 2.4, 2.4 | 220
sisal.it | ML | 1 | 26 (22), -16.4, -0.2 | 2, 2.4, 2.4 | 6
sisal.it | OU | 66 | 1392 (1119), -16.4, -0.2 | 123, 2.4, 2.4 | 396
- mercati non classificati (righe): [('Over Under Team 1 (incl. overtime)', 21905), ('Over Under Team 2 (incl. overtime)', 21725), ('Over Under Team 1 First Half', 6986), ('Over Under Team 2 First Half', 6547), ('Over Under Second Half (incl. overtime)', 5242), ('Over Under Second Quarter', 4633), ('Over Under First Quarter', 4378), ('Over Under Team 1 Second Half (incl. overtime)', 4370), ('Handicap Second Quarter', 4309), ('Over U
- testa a testa bet365.it mercato 111 (Winner (incl. overtime)): {'111': {'righe': 367, 'prima': 14, 'primo': '2026-12-01T05:07:20.965Z', 'ultimo': '2026-12-02T03:00:59.982Z', 'distinti': 75}, '112': {'righe': 372, 'prima': 14, 'primo': '2026-12-01T05:07:20.965Z', 'ultimo': '2026-12-02T03:00:59.982Z', 'distinti': 79}}
- testa a testa pinnacle mercato 111 (Winner (incl. overtime)): {'111': {'righe': 757, 'prima': 115, 'primo': '2026-12-01T02:05:10.829Z', 'ultimo': '2026-12-02T02:17:38.646Z', 'distinti': 244}, '112': {'righe': 757, 'prima': 115, 'primo': '2026-12-01T02:05:10.829Z', 'ultimo': '2026-12-02T02:17:38.646Z', 'distinti': 240}}
- testa a testa sisal.it mercato 111 (Winner (incl. overtime)): {'111': {'righe': 14, 'prima': 13, 'primo': '2026-12-01T07:36:53.389Z', 'ultimo': '2026-12-02T02:22:08.483Z', 'distinti': 5}, '112': {'righe': 14, 'prima': 13, 'primo': '2026-12-01T07:36:53.389Z', 'ultimo': '2026-12-02T02:22:08.483Z', 'distinti': 4}}
- serie complete del testa a testa in data/oddspapi/probe_testa_a_testa.json
Chiamate del mese: 63/240