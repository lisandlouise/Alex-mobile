# Verifica fonti - 2026-12-02 10:33 UTC
## 1b. OddsPapi: partite e storico quote
## 1a. Catalogo bookmaker OddsPapi
- /bookmakers: HTTP 200, 325 voci
- campi di una voce: ['bookmakerName', 'cloneOf', 'liveOdds', 'slug']
- bookmaker italiani nel catalogo: 15
    888sport.it        888Sport IT            live=True clone di=None
    admiralbet.it      AdmiralBet IT          live=True clone di=None
    bet365.it          bet365 IT              live=False clone di=None
    betfair.it         Betfair IT             live=True clone di=betfair-spb
    betflag.it         BetFlag IT             live=True clone di=goldbet.it
    eurobet.it         Eurobet IT             live=True clone di=None
    goldbet.it         Goldbet IT             live=True clone di=None
    leovegas.it        LeoVegas IT            live=True clone di=None
    lottomatica.it     Lottomatica IT         live=True clone di=goldbet.it
    netbet.it          NetBet IT              live=True clone di=None
    planetwin365.it    Planetwin365 IT        live=True clone di=goldbet.it
    pokerstars.it      PokerStars IT          live=True clone di=sisal.it
    quigioco.it        Quigioco IT            live=True clone di=None
    sisal.it           Sisal IT               live=True clone di=None
    snai.it            Snai IT                live=True clone di=sisal.it
- ricerca dei nomi richiesti nell'intero catalogo:
    sisal         sisal.it
    snai          snai.it(clone di sisal.it)
    lottomatica   lottomatica.it(clone di goldbet.it)
    goldbet       goldbet.it
    better        NESSUNO
    eurobet       eurobet.it
    betflag       betflag.it(clone di goldbet.it)
    planetwin     planetwin365.it(clone di goldbet.it)
    williamhill   williamhill, williamhill-nj(clone di caesars)
    william hill  NESSUNO
    bwin          bwin, bwin.de, bwin.dk, bwin.es, bwin.fr
    betsson       betsson
    admiral       admiralbet.ba(clone di admiralbet.rs), admiralbet.it, admiralbet.me(clone di admiralbet.rs), admiralbet.rs
    marathon      marathonbet
    betfair       betfair-ex, betfair.es(clone di betfair-spb), betfair.it(clone di betfair-spb)
    pinnacle      pinnacle, pinnacle+30, pinnacle+5
    bet365        bet365, bet365-nj(clone di bet365), bet365.bet.ar, bet365.de, bet365.es, bet365.fr, bet365.gr, bet365.it, bet365.nl
- /tournaments?sportId=11: HTTP 200, 628 voci
    NBA?: {'tournamentId': 132, 'tournamentSlug': 'nba', 'tournamentName': 'NBA', 'categorySlug': 'usa', 'categoryName': 'USA', 'futureFixtures': 942, 'upcomingFixtures':
    NBA?: {'tournamentId': 875, 'tournamentSlug': 'nba-all-star-game', 'tournamentName': 'NBA All Star Game', 'categorySlug': 'usa', 'categoryName': 'USA', 'futureFixture
    NBA?: {'tournamentId': 2382, 'tournamentSlug': 'nba-preseason', 'tournamentName': 'NBA Preseason', 'categorySlug': 'usa', 'categoryName': 'USA', 'futureFixtures': 0, 
    NBA?: {'tournamentId': 23881, 'tournamentSlug': 'nba-rising-stars', 'tournamentName': 'NBA Rising Stars', 'categorySlug': 'usa', 'categoryName': 'USA', 'futureFixture
- tournamentId NBA: 132
- questa settimana: /fixtures 2026-11-24..2026-11-30 -> HTTP 200, 46 partite
    scelta: {'fixtureId': 'id1100013273719792', 'participant1Id': 3414, 'participant2Id': 5539, 'sportId': 11, 'tournamentId': 132, 'seasonId': 142074, 'statusId': 2, 'hasOdds': False, 'startTime': '2026-11-29T23:00:00.000Z', 'trueS
- stagione scorsa (2025-26): /fixtures 2025-11-26..2025-12-02 -> HTTP 200, 42 partite
    scelta: {'fixtureId': 'id1100013262887963', 'participant1Id': 3425, 'participant2Id': 3415, 'sportId': 11, 'tournamentId': 132, 'seasonId': 131631, 'statusId': 2, 'hasOdds': False, 'startTime': '2025-11-29T03:00:00.000Z', 'trueS
- due stagioni fa (2024-25): /fixtures 2024-11-26..2024-12-02 -> HTTP 200, 49 partite
    scelta: {'fixtureId': 'id1100013252630111', 'participant1Id': 3429, 'participant2Id': 3427, 'sportId': 11, 'tournamentId': 132, 'seasonId': 119257, 'statusId': 2, 'hasOdds': False, 'startTime': '2024-11-28T01:30:00.000Z', 'trueS
### questa settimana: id1100013273719792
- pinnacle+bet365+bet365.it [pinnacle,bet365,bet365.it]: HTTP 200
    outcomes: 1585 mercati, 97593 righe con orario in totale
      mercato 112: 1 esiti, righe [820], primo ['2026-11-29T01:58:51.170Z', 4.45] -> ultimo ['2026-11-30T01:43:51.736Z', 2.85]
      mercato 111: 1 esiti, righe [799], primo ['2026-11-29T01:58:51.170Z', 1.23] -> ultimo ['2026-11-30T01:43:51.736Z', 1.454]
      mercato 11345: 1 esiti, righe [347], primo ['2026-11-29T14:39:23.603Z', 3.52] -> ultimo ['2026-11-30T00:08:36.464Z', 4.86]
      mercato 11344: 1 esiti, righe [330], primo ['2026-11-29T14:39:23.603Z', 1.332] -> ultimo ['2026-11-30T00:08:36.464Z', 1.175]
      mercato 111642: 1 esiti, righe [327], primo ['2026-11-29T08:00:04.651Z', 2.22] -> ultimo ['2026-11-30T01:32:37.044Z', 1.83]
      mercato 111643: 1 esiti, righe [307], primo ['2026-11-29T08:00:04.651Z', 1.58] -> ultimo ['2026-11-30T01:32:37.044Z', 1.9]
      mercato 112614: 16 esiti, righe [16, 25, 25, 25], primo ['2026-11-29T08:00:04.651Z', 4.75] -> ultimo ['2026-11-30T01:00:34.834Z', 4.2]
      mercato 11411: 1 esiti, righe [300], primo ['2026-11-29T01:58:51.170Z', 1.68] -> ultimo ['2026-11-30T00:12:52.176Z', 1.628]
      mercato 11409: 1 esiti, righe [300], primo ['2026-11-29T01:58:51.170Z', 1.632] -> ultimo ['2026-11-30T00:12:52.176Z', 1.568]
- italiano singolo [bet365.it,sisal.it]: HTTP 200
    outcomes: 1658 mercati, 78778 righe con orario in totale
      mercato 111460: 1 esiti, righe [386], primo ['2026-11-29T22:39:19.980Z', 1.23] -> ultimo ['2026-11-30T01:24:49.708Z', 3.05]
      mercato 111640: 1 esiti, righe [380], primo ['2026-11-29T22:39:19.980Z', 2.3] -> ultimo ['2026-11-30T01:32:31.217Z', 1.9]
      mercato 111461: 1 esiti, righe [379], primo ['2026-11-29T22:39:19.980Z', 3.75] -> ultimo ['2026-11-30T01:24:49.708Z', 1.34]
      mercato 111456: 1 esiti, righe [366], primo ['2026-11-29T22:39:19.980Z', 1.16] -> ultimo ['2026-11-30T01:32:37.044Z', 1.83]
      mercato 111457: 1 esiti, righe [363], primo ['2026-11-29T22:39:19.980Z', 4.5] -> ultimo ['2026-11-30T01:32:37.044Z', 1.9]
      mercato 111638: 1 esiti, righe [352], primo ['2026-11-29T23:12:51.499Z', 2.3] -> ultimo ['2026-11-30T01:32:28.552Z', 1.66]
      mercato 111625: 1 esiti, righe [347], primo ['2026-11-29T22:39:19.980Z', 2.75] -> ultimo ['2026-11-30T01:21:59.667Z', 11.5]
      mercato 111641: 1 esiti, righe [344], primo ['2026-11-29T22:39:19.980Z', 1.55] -> ultimo ['2026-11-30T01:32:31.217Z', 1.83]
      mercato 111621: 1 esiti, righe [338], primo ['2026-11-29T22:39:19.980Z', 3.35] -> ultimo ['2026-11-30T01:21:23.685Z', 17.0]
- italiano singolo [bet365.it,goldbet.it]: HTTP 200
    outcomes: 1249 mercati, 87693 righe con orario in totale
      mercato 111460: 1 esiti, righe [386], primo ['2026-11-29T22:39:19.980Z', 1.23] -> ultimo ['2026-11-30T01:24:49.708Z', 3.05]
      mercato 111640: 1 esiti, righe [380], primo ['2026-11-29T22:39:19.980Z', 2.3] -> ultimo ['2026-11-30T01:32:31.217Z', 1.9]
      mercato 111461: 1 esiti, righe [379], primo ['2026-11-29T22:39:19.980Z', 3.75] -> ultimo ['2026-11-30T01:24:49.708Z', 1.34]
      mercato 111456: 1 esiti, righe [366], primo ['2026-11-29T22:39:19.980Z', 1.16] -> ultimo ['2026-11-30T01:32:37.044Z', 1.83]
      mercato 111457: 1 esiti, righe [363], primo ['2026-11-29T22:39:19.980Z', 4.5] -> ultimo ['2026-11-30T01:32:37.044Z', 1.9]
      mercato 111638: 1 esiti, righe [352], primo ['2026-11-29T23:12:51.499Z', 2.3] -> ultimo ['2026-11-30T01:32:28.552Z', 1.66]
      mercato 111625: 1 esiti, righe [347], primo ['2026-11-29T22:39:19.980Z', 2.75] -> ultimo ['2026-11-30T01:21:59.667Z', 11.5]
      mercato 111641: 1 esiti, righe [344], primo ['2026-11-29T22:39:19.980Z', 1.55] -> ultimo ['2026-11-30T01:32:31.217Z', 1.83]
      mercato 111621: 1 esiti, righe [338], primo ['2026-11-29T22:39:19.980Z', 3.35] -> ultimo ['2026-11-30T01:21:23.685Z', 17.0]
- italiano singolo [bet365.it,eurobet.it]: HTTP 200
    outcomes: 1229 mercati, 94701 righe con orario in totale
      mercato 112: 1 esiti, righe [416], primo ['2026-11-29T08:00:04.651Z', 4.65] -> ultimo ['2026-11-30T01:52:04.087Z', 10.0]
      mercato 111: 1 esiti, righe [406], primo ['2026-11-29T08:00:04.651Z', 1.2] -> ultimo ['2026-11-30T01:52:04.087Z', 1.045]
      mercato 111460: 1 esiti, righe [386], primo ['2026-11-29T22:39:19.980Z', 1.23] -> ultimo ['2026-11-30T01:24:49.708Z', 3.05]
      mercato 111640: 1 esiti, righe [380], primo ['2026-11-29T22:39:19.980Z', 2.3] -> ultimo ['2026-11-30T01:32:31.217Z', 1.9]
      mercato 111461: 1 esiti, righe [379], primo ['2026-11-29T22:39:19.980Z', 3.75] -> ultimo ['2026-11-30T01:24:49.708Z', 1.34]
      mercato 111456: 1 esiti, righe [366], primo ['2026-11-29T22:39:19.980Z', 1.16] -> ultimo ['2026-11-30T01:32:37.044Z', 1.83]
      mercato 111457: 1 esiti, righe [363], primo ['2026-11-29T22:39:19.980Z', 4.5] -> ultimo ['2026-11-30T01:32:37.044Z', 1.9]
      mercato 111638: 1 esiti, righe [352], primo ['2026-11-29T23:12:51.499Z', 2.3] -> ultimo ['2026-11-30T01:32:28.552Z', 1.66]
      mercato 111625: 1 esiti, righe [347], primo ['2026-11-29T22:39:19.980Z', 2.75] -> ultimo ['2026-11-30T01:21:59.667Z', 11.5]
- italiano singolo [bet365.it,admiralbet.it]: HTTP 200
    outcomes: 1371 mercati, 102336 righe con orario in totale
      mercato 112: 1 esiti, righe [416], primo ['2026-11-29T08:00:04.651Z', 4.65] -> ultimo ['2026-11-30T01:52:04.087Z', 10.0]
      mercato 111: 1 esiti, righe [406], primo ['2026-11-29T08:00:04.651Z', 1.2] -> ultimo ['2026-11-30T01:52:04.087Z', 1.045]
      mercato 111460: 1 esiti, righe [386], primo ['2026-11-29T22:39:19.980Z', 1.23] -> ultimo ['2026-11-30T01:24:49.708Z', 3.05]
      mercato 111640: 1 esiti, righe [380], primo ['2026-11-29T22:39:19.980Z', 2.3] -> ultimo ['2026-11-30T01:32:31.217Z', 1.9]
      mercato 111461: 1 esiti, righe [379], primo ['2026-11-29T22:39:19.980Z', 3.75] -> ultimo ['2026-11-30T01:24:49.708Z', 1.34]
      mercato 111696: 12 esiti, righe [35, 42, 33, 23], primo ['2026-11-29T11:38:21.113Z', 4.73] -> ultimo ['2026-11-29T22:53:36.908Z', 6.09]
      mercato 111456: 1 esiti, righe [366], primo ['2026-11-29T22:39:19.980Z', 1.16] -> ultimo ['2026-11-30T01:32:37.044Z', 1.83]
      mercato 111457: 1 esiti, righe [363], primo ['2026-11-29T22:39:19.980Z', 4.5] -> ultimo ['2026-11-30T01:32:37.044Z', 1.9]
      mercato 111694: 12 esiti, righe [32, 45, 29, 13], primo ['2026-11-29T11:39:05.581Z', 4.37] -> ultimo ['2026-11-29T22:53:36.908Z', 4.93]
### stagione scorsa (2025-26): id1100013262887963
- pinnacle+bet365+bet365.it [pinnacle,bet365,bet365.it]: HTTP 404
     �      � ʱ �@  �_ �� �Y �:K����y��,H�[�>ކ�n���o��E��� k4sMT��f�V�����,��y �� �FZ�Щ�@ʒ^в��mU�YK���������G_5�   
- ripetizione senza bet365 internazionale [pinnacle,bet365.it]: HTTP 404
     �      � ʱ �@  �_ �� �Y �:K����y��,H�[�>ކ�n���o��E��� k4sMT��f�V�����,��y �� �FZ�Щ�@ʒ^в��mU�YK���������G_5�   
### due stagioni fa (2024-25): id1100013252630111
- pinnacle+bet365+bet365.it [pinnacle,bet365,bet365.it]: HTTP 404
     �      � ʱ �@  �_ �� �Y �:K����y��,H�[�>ކ�n���o��E��� k4sMT��f�V�����,��y �� �FZ�Щ�@ʒ^в��mU�YK���������G_5�   
- ripetizione senza bet365 internazionale [pinnacle,bet365.it]: HTTP 404
     �      � ʱ �@  �_ �� �Y �:K����y��,H�[�>ކ�n���o��E��� k4sMT��f�V�����,��y �� �FZ�Щ�@ʒ^в��mU�YK���������G_5�   
## 2. Bookmaker di Diretta.it per l'NBA (versione italiana)
- partite campione con risposta valida: 18 (6 stagioni, 3 ciascuna)
- bookmaker nell'elenco (17):
    id 1119  Admiralbet.it          partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x18, ASIAN_HANDICAP/FIRST_QUARTER x18, ASIAN_HANDICAP/FULL_TIME x18, ASIAN_HANDICAP/FULL_TIME+
    id 419   bet365.it              partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x18, ASIAN_HANDICAP/FIRST_QUARTER x18, ASIAN_HANDICAP/FULL_TIME+OT x18, HOME_AWAY/FIRST_HALF x
    id 823   BetflagIT              partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x9, ASIAN_HANDICAP/FIRST_QUARTER x9, ASIAN_HANDICAP/FULL_TIME x18, ASIAN_HANDICAP/FULL_TIME+OT
    id 773   BetssonIT              partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x9, ASIAN_HANDICAP/FIRST_QUARTER x9, ASIAN_HANDICAP/FULL_TIME x9, ASIAN_HANDICAP/FULL_TIME+OT 
    id 53    bwin.it                partite con quote 18/18; mercati: ASIAN_HANDICAP/FULL_TIME+OT x18, HOME_AWAY/FULL_TIME+OT x18, HOME_DRAW_AWAY/FULL_TIME x9, ODD_OR_EVEN/FULL_TIME x15, OVE
    id 1185  DAZN Bet IT            partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x15, ASIAN_HANDICAP/FIRST_QUARTER x15, ASIAN_HANDICAP/FULL_TIME x15, ASIAN_HANDICAP/FULL_TIME+
    id 548   Domusbet               partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x18, ASIAN_HANDICAP/FIRST_QUARTER x18, ASIAN_HANDICAP/FULL_TIME x18, ASIAN_HANDICAP/FULL_TIME+
    id 322   Eurobet.it             partite con quote 18/18; mercati: ASIAN_HANDICAP/FULL_TIME x3, EUROPEAN_HANDICAP/FULL_TIME x3, HOME_AWAY/FULL_TIME+OT x18, HOME_DRAW_AWAY/FULL_TIME x6, OD
    id 188   GoldBet                partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x9, ASIAN_HANDICAP/FIRST_QUARTER x9, ASIAN_HANDICAP/FULL_TIME x10, ASIAN_HANDICAP/FULL_TIME+OT
    id 335   Lottomatica            partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x9, ASIAN_HANDICAP/FIRST_QUARTER x9, ASIAN_HANDICAP/FULL_TIME x13, ASIAN_HANDICAP/FULL_TIME+OT
    id 1273  Marathonbet.it         partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x15, ASIAN_HANDICAP/FIRST_QUARTER x15, ASIAN_HANDICAP/FULL_TIME x15, ASIAN_HANDICAP/FULL_TIME+
    id 897   Netwin                 partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x9, ASIAN_HANDICAP/FIRST_QUARTER x9, ASIAN_HANDICAP/FULL_TIME x9, ASIAN_HANDICAP/FULL_TIME+OT 
    id 467   Planetwin365           partite con quote 18/18; mercati: ASIAN_HANDICAP/FULL_TIME x6, ASIAN_HANDICAP/FULL_TIME+OT x12, HALF_FULL_TIME/FULL_TIME x6, HOME_AWAY/FULL_TIME+OT x18, H
    id 159   Sisal                  partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x12, ASIAN_HANDICAP/FIRST_QUARTER x2, ASIAN_HANDICAP/FULL_TIME x18, ASIAN_HANDICAP/FULL_TIME+O
    id 199   SNAI                   partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x3, ASIAN_HANDICAP/FIRST_QUARTER x3, ASIAN_HANDICAP/FULL_TIME x6, ASIAN_HANDICAP/FULL_TIME+OT 
    id 489   Starvegas.it           partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x18, ASIAN_HANDICAP/FIRST_QUARTER x18, ASIAN_HANDICAP/FULL_TIME x18, ASIAN_HANDICAP/FULL_TIME+
    id 372   WilliamHill.it         partite con quote 18/18; mercati: ASIAN_HANDICAP/FIRST_HALF x18, ASIAN_HANDICAP/FIRST_QUARTER x18, ASIAN_HANDICAP/FULL_TIME x6, ASIAN_HANDICAP/FULL_TIME+O
## 3. Confronto a mano OddsPapi / Diretta.it (stessa partita recente)
- Diretta.it: 1795993200 Portland Trail Blazers - New Orleans Pelicans, 112-109 (id WjEI5Aj2)
    Diretta bet365 vincente casa: apertura 1.19, chiusura 1.17
    Diretta bet365 vincente ospite: apertura 4.9, chiusura 5.5
Richieste OddsPapi usate: 14 (tetto 45)