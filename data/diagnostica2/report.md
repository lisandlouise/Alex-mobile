# Diagnostica 2 - 2026-11-30 12:51 UTC
## 1. Pagina partita
- HTTP 200, 314715 caratteri
## Configurazione feed in pagina partita
- feed_sign = ['SW9D1eZo']
- feedSign = non trovato
- url_prefix = non trovato
- feed_resolver = ['{']
- x-fsign = non trovato
- script esterni: 36
- riferimenti a bet365 nella pagina: 40 (salvati in bet365_ctx.txt)
  > ata: {"default":[{"main_bookmaker_id":"419","project_id":"400","geo_ip":"default","name":"bet365.it","has_inplay_odds":"0"}],"IT":[{"main_bookmaker_id":"419","project_id":"400","ge
  > lay_odds":"0"}],"IT":[{"main_bookmaker_id":"419","project_id":"400","geo_ip":"IT","name":"bet365.it","has_inplay_odds":"1"},{"main_bookmaker_id":"773","project_id":"400","geo_ip":"
  > as_inplay_odds":"1"},{"main_bookmaker_id":"1243","project_id":"400","geo_ip":"FR","name":"Bet365.fr","has_inplay_odds":"1"}],"GR":[{"main_bookmaker_id":"16","project_id":"400","geo
  > play_odds":"1"}],"GR":[{"main_bookmaker_id":"16","project_id":"400","geo_ip":"GR","name":"bet365","has_inplay_odds":"1"},{"main_bookmaker_id":"409","project_id":"400","geo_ip":"GR"
  > play_odds":"1"}],"CH":[{"main_bookmaker_id":"16","project_id":"400","geo_ip":"CH","name":"bet365","has_inplay_odds":"1"},{"main_bookmaker_id":"3","project_id":"400","geo_ip":"CH","
  > "has_inplay_odds":"0"},{"main_bookmaker_id":"16","project_id":"400","geo_ip":"DE","name":"bet365","has_inplay_odds":"0"}],"US:USDC":[{"main_bookmaker_id":"1133","project_id":"400",
## 2. Pagina stagione passata: https://www.diretta.it/basket/usa/nba-2025-2026/risultati/
- HTTP 200, 420200 caratteri
## Configurazione feed in pagina stagione
- feed_sign = ['SW9D1eZo']
- feedSign = non trovato
- url_prefix = non trovato
- feed_resolver = ['{']
- x-fsign = non trovato
- possibili nomi di feed (tr_/t_/r_/f_...): nessuno
- parametri vicino ad allEventsCount: [('allEventsCount', '1384')]
- parametri vicino ad allEventsCount: [('allEventsCount', '0')]
- parametri vicino ad allEventsCount: [('allEventsCount', '1384'), ('seasonId', '187')]
- parametri vicino ad allEventsCount: [('allEventsCount', '0'), ('seasonId', '187')]
- 'mostra altre': US_IFRAME_SHORT_FIN_APEN":"Dopo Rigori","TRANS_RUGBY_UNION_MATCH_STATUS_IFRAME_SHORT_PEN":"Rigori","TRANS_SHOW":"Mostra","TRANS_SHOW_MATCH_DETAIL":"MOSTRA I DETTAGLI DELLA PARTITA","TRANS_SHOW_MORE":"Mostra altri","TRANS_SHOW_MORE_STREAMS":"Altre dirette video","TRANS_SNOOKER_BEST_OF_FRAMES":"Al meg
- 'mostra altre': essun vincitore","TRANS_TOURNAMENT_PAGE_ODDS_COMPARISON":"Comp. quote","TRANS_TOURNAMENT_PAGE_RESULTS":"Risultati","TRANS_TOURNAMENT_PAGE_SEASON":"Stagione","TRANS_TOURNAMENT_PAGE_SHOW_MORE_MATCHES":"Mostra più incontri","TRANS_TOURNAMENT_PAGE_STANDINGS_DRAW":"Tabellone","TRANS_TOURNAMENT_PAGE_STAND
- 'mostra altre': s" class="fs-table tournament-page"></div><table id="tournament-page-summary-results-more" style="display: none" class="link-more-games"><tbody><tr><td><a href="/basket/usa/nba-2025-2026/risultati/">Mostra più incontri</a></td></tr></tbody></table></div> <script type="text/javascript"> if(!cjs.initi
## 3. Codice JavaScript (anche moduli caricati dinamicamente)
- file JS analizzati: 150
- ricorrenze per termine: {'getOddsQuery': 2, 'getPrematchOddsExtendedQuery': 2, 'getDetailSummaryOddsFormQuery': 2, 'ODDS_COMPARISON': 28, 'fsdsFetcherOdds': 4, 'feed_resolver': 12, 'feed_sign': 13, 'x-fsign': 0, 'bettingType': 7, 'BETTING_TYPE': 4, 'HOME_AWAY': 16, 'OVER_UNDER': 20, 'betScope': 4, 'bookmakerId': 11, 'bookmakerIds': 4, 'oddsFormat': 7}
- ID operazione (NOME_QUERY=id) trovati: 49, elenco in op_ids.txt
  LEAGUE_PAGE_SINGLE_EVENT_PREMATCH_ODDS_QUERY=lpsepo
  LEAGUE_WINNER_ODDS_QUERY=lwo
  LEAGUE_WINNER_TOP_ODDS_QUERY=lwto
  TEAM_WINNER_ODDS_QUERY=two
  TEAM_WINNER_TOP_ODDS_QUERY=twto
## 4. Prove sull'endpoint quote
- LEAGUE_PAGE_SINGLE_EVENT_PREMATCH_ODDS_QUERY=lpsepo -> HTTP 404, 16 car., bet365: False
    > Query not stored
- LEAGUE_WINNER_ODDS_QUERY=lwo -> HTTP 202, 11 car., bet365: False
    > {"data":{}}
- LEAGUE_WINNER_TOP_ODDS_QUERY=lwto -> HTTP 202, 11 car., bet365: False
    > {"data":{}}
- TEAM_WINNER_ODDS_QUERY=two -> HTTP 202, 11 car., bet365: False
    > {"data":{}}
- TEAM_WINNER_TOP_ODDS_QUERY=twto -> HTTP 202, 11 car., bet365: False
    > {"data":{}}