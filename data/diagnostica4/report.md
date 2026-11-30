# Diagnostica 4 - 2026-11-30 15:39 UTC
- pagina partita: HTTP 200, 314713 caratteri
- feed_sign: SW9D1eZo
## 1. Codice JavaScript (ricerca completa)
- file JS analizzati: 655 (454 secondi)
- costanti ODDS/BETTING/BOOKMAKER/COMPARISON: 56 (consts.txt)
- nomi usati come X.NOME con ODDS/PREMATCH/COMPARISON: 32
  uso: BLOCK_TYPE_ODDS_COMPARISON (BlockTypeList.CiNNAMW.js)
  uso: BONUS_COMPARISON_TAB (EventStageTypeList.D6csL8G.js)
  uso: BONUS_OUTRIGHT_ODDS (detail.0kdNYFS.js)
  uso: DETAIL_LIVE_ODDS_UPDATE (DetailMyTeams.DP3wNzm.js)
  uso: DETAIL_SUMMARY_ODDS_FORM (HashQueries.Bhn34hO.js)
  uso: DETAIL_SUMMARY_ODDS_TOP_STATISTCS_2 (HashQueries.Bhn34hO.js)
  uso: DETAIL_SUMMARY_ODDS_TOP_STATISTCS_UPDATE (HashQueries.Bhn34hO.js)
  uso: FROM_BONUS_OUTRIGHT_ODDS (DetailMyTeams.DP3wNzm.js)
  uso: FROM_DETAIL_BONUS_ODDS_COMPARISON (DetailMyTeams.DP3wNzm.js)
  uso: FROM_H2H_ODDS (DetailMyTeams.DP3wNzm.js)
  uso: FROM_LIVE_ODDS (DetailMyTeams.DP3wNzm.js)
  uso: FROM_OUTRIGHT_ODDS (DetailMyTeams.DP3wNzm.js)
  uso: FROM_PARTICIPANT_PREMATCH_ODDS (DetailMyTeams.DP3wNzm.js)
  uso: FROM_PREMATCH_ODDS (DetailMyTeams.DP3wNzm.js)
  uso: FULL_ODDS (core-js.DhtGSBP.js)
  uso: LEAGUE_PAGE_SINGLE_EVENT_PREMATCH_ODDS_QUERY (FirstLeg.BFuLCsS.js)
  uso: LEAGUE_WINNER_ODDS (HashQueries.Bhn34hO.js)
  uso: LIVE_ODDS_BETTING_MENU (DetailMyTeams.DP3wNzm.js)
  uso: ODDS_COMPARISON (detail.0kdNYFS.js)
  uso: ODDS_EVENT_COMPARISON (HashQueries.Bhn34hO.js)
  uso: ODDS_EVENT_PREMATCH (HashQueries.Bhn34hO.js)
  uso: ODDS_EVENT_PREMATCH_EXTENDED (DetailMyTeams.DP3wNzm.js)
  uso: ODDS_PREMATCH (modules.D5yKO3u.js)
  uso: OUTRIGHT_ODDS (detail.0kdNYFS.js)
  uso: OUTRIGHT_ODDS_TAB (detail.0kdNYFS.js)
  uso: PREMATCH_ODDS_BETTING_MENU (DetailMyTeams.DP3wNzm.js)
  uso: TAB_ID_ODDS (TabsList.DRunhq-.js)
  uso: TAB_ON_DETAIL_ODDS (oddsTab.BykULYA.js)
  uso: TAB_ON_SUMMARY_ODDS (detail.0kdNYFS.js)
  uso: TOURNAMENT_ODDS (core-js.DhtGSBP.js)
  uso: UNAVAILABLE_ODDS (ServiceStatusBox.B3g-mx6.js)
  uso: UPDATED_ODDS (core-js.DhtGSBP.js)
  const: BLOCK_TYPE_ODDS_COMPARISON=odds_comparison (BlockTypeList.CiNNAMW.js)
  const: BONUS_COMPARISON_TAB=SCN_TAB_BONUS_COMPARISON (EventStageTypeList.D6csL8G.js)
  const: BONUS_OUTRIGHT_ODDS=bonus-outright-odds (detail.0kdNYFS.js)
  const: DETAIL_LIVE_ODDS_UPDATE=dloou (HashQueries.Bhn34hO.js)
  const: DETAIL_SUMMARY_ODDS_FORM=dsof (HashQueries.Bhn34hO.js)
  const: DETAIL_SUMMARY_ODDS_TOP_STATISTCS_2=dsos2 (HashQueries.Bhn34hO.js)
  const: DETAIL_SUMMARY_ODDS_TOP_STATISTCS_UPDATE=dsosu (HashQueries.Bhn34hO.js)
  const: FULL_ODDS=full-odds (FeedTypeList.CY63kja.js)
  const: LEAGUE_PAGE_SINGLE_EVENT_PREMATCH_ODDS_QUERY=lpsepo (detail.0kdNYFS.js)
  const: ODDS=ODDS (detail.0kdNYFS.js)
  const: ODDS_COMPARISON=ODDS_COMPARISON (detail.0kdNYFS.js)
  const: ODDS_EVENT_COMPARISON=oce (HashQueries.Bhn34hO.js)
  const: ODDS_EVENT_LIVE_2=ole2 (HashQueries.Bhn34hO.js)
  const: ODDS_EVENT_PREMATCH=ope (HashQueries.Bhn34hO.js)
  const: ODDS_EVENT_PREMATCH_EXTENDED=ope2 (HashQueries.Bhn34hO.js)
  const: OUTRIGHT_ODDS=outright-odds (detail.0kdNYFS.js)
  const: OUTRIGHT_ODDS_TAB=OUTRIGHT_ODDS_TAB (detail.0kdNYFS.js)
  const: TAB_ON_DETAIL_ODDS=SCN_TAB_DETAIL_ODDS (EventStageTypeList.D6csL8G.js)
  const: TAB_ON_SUMMARY_ODDS=SCN_TAB_SUMMARY_ODDS (EventStageTypeList.D6csL8G.js)
  const: TOURNAMENT_ODDS=tournament-odds (FeedTypeList.CY63kja.js)
  const: UPDATED_ODDS=updated-odds (FeedTypeList.CY63kja.js)
- scope scommessa: [('FIRST_HALF', '1hf'), ('FIRST_PERIOD', '1per'), ('FIRST_QUARTER', '1qrt'), ('FIRST_SET', 'set1'), ('FULL_TIME', 'ft'), ('HOME_AWAY', 'moneyline'), ('HOME_DRAW_AWAY', '1x2'), ('ODD_OR_EVEN', 'oddeven'), ('SECOND_HALF', '2hf'), ('SECOND_SET', 'set2')]
## 2. Prove richieste quote (evento 2gerMVzq, bookmaker 419)
- ID candidati: 9
- odds_DETAIL_LIVE_ODDS_UPDATE_dloou -> HTTP 404, 16 car., bet365/id: False
    > Query not stored
- live400_DETAIL_LIVE_ODDS_UPDATE_dloou -> HTTP 200, 116 car., bet365/id: False
    > {"data":{"findEventById":{"__typename":"Event","id":"2gerMVzq","shouldUpdate":false,"updateLiveOddsOverview":n
- odds_DETAIL_SUMMARY_ODDS_FORM_dsof -> HTTP 404, 16 car., bet365/id: False
    > Query not stored
- live400_DETAIL_SUMMARY_ODDS_FORM_dsof -> HTTP 400, 263 car., bet365/id: False
    > <!DOCTYPE html> <html> <head> <title>400 Bad Request.</title> </head> <body> <h1>Error 400 Bad Request.</h1> <
- odds_DETAIL_SUMMARY_ODDS_TOP_STATISTCS_2_dsos2 -> HTTP 404, 16 car., bet365/id: False
    > Query not stored
- live400_DETAIL_SUMMARY_ODDS_TOP_STATISTCS_2_dsos2 -> HTTP 400, 263 car., bet365/id: False
    > <!DOCTYPE html> <html> <head> <title>400 Bad Request.</title> </head> <body> <h1>Error 400 Bad Request.</h1> <
- odds_DETAIL_SUMMARY_ODDS_TOP_STATISTCS_UPDATE_dsosu -> HTTP 404, 16 car., bet365/id: False
    > Query not stored
- live400_DETAIL_SUMMARY_ODDS_TOP_STATISTCS_UPDATE_dsosu -> HTTP 400, 263 car., bet365/id: False
    > <!DOCTYPE html> <html> <head> <title>400 Bad Request.</title> </head> <body> <h1>Error 400 Bad Request.</h1> <
- odds_LEAGUE_PAGE_SINGLE_EVENT_PREMATCH_ODDS_QUERY_lpsepo -> HTTP 404, 16 car., bet365/id: False
    > Query not stored
- live400_LEAGUE_PAGE_SINGLE_EVENT_PREMATCH_ODDS_QUERY_lpsepo -> HTTP 400, 263 car., bet365/id: False
    > <!DOCTYPE html> <html> <head> <title>400 Bad Request.</title> </head> <body> <h1>Error 400 Bad Request.</h1> <
- odds_ODDS_EVENT_COMPARISON_oce -> HTTP 400, 262 car., bet365/id: False
    > <!DOCTYPE html> <html> <head> <title>400 Bad Request.</title> </head> <body> <h1>Error 400 Bad Request.</h1> <
- live400_ODDS_EVENT_COMPARISON_oce -> HTTP 404, 16 car., bet365/id: False
    > Query not stored
- odds_ODDS_EVENT_LIVE_2_ole2 -> HTTP 404, 16 car., bet365/id: False
    > Query not stored
- live400_ODDS_EVENT_LIVE_2_ole2 -> HTTP 200, 302 car., bet365/id: False
    > {"data":{"findLiveOddsForBookmaker":{"__typename":"EventLiveOddsOverview","shouldUpdate":false,"subscriptionSu
- odds_ODDS_EVENT_PREMATCH_ope -> HTTP 404, 548 car., bet365/id: False
    > <html> <head><title>404 Not Found</title></head> <body> <center><h1>404 Not Found</h1></center> <hr><center>ng
- live400_ODDS_EVENT_PREMATCH_ope -> HTTP 404, 548 car., bet365/id: False
    > <html> <head><title>404 Not Found</title></head> <body> <center><h1>404 Not Found</h1></center> <hr><center>ng
- odds_ODDS_EVENT_PREMATCH_EXTENDED_ope2 -> HTTP 200, 99 car., bet365/id: False
    > {"data":{"findPrematchOddsForBookmaker":null},"extensions":{"significantFeedTimestamp":1796053622}}
- live400_ODDS_EVENT_PREMATCH_EXTENDED_ope2 -> HTTP 404, 16 car., bet365/id: False
    > Query not stored
- risposte utili: 3
- live400_DETAIL_LIVE_ODDS_UPDATE_dloou_HOME_AWAY -> HTTP 200, 116 car., bet365/id: False
    > {"data":{"findEventById":{"__typename":"Event","id":"2gerMVzq","shouldUpdate":false,"updateLiveOddsOverview":n
- live400_DETAIL_LIVE_ODDS_UPDATE_dloou_OVER_UNDER -> HTTP 200, 116 car., bet365/id: False
    > {"data":{"findEventById":{"__typename":"Event","id":"2gerMVzq","shouldUpdate":false,"updateLiveOddsOverview":n
- live400_ODDS_EVENT_LIVE_2_ole2_HOME_AWAY -> HTTP 200, 302 car., bet365/id: False
    > {"data":{"findLiveOddsForBookmaker":{"__typename":"EventLiveOddsOverview","shouldUpdate":false,"subscriptionSu
- live400_ODDS_EVENT_LIVE_2_ole2_OVER_UNDER -> HTTP 200, 303 car., bet365/id: False
    > {"data":{"findLiveOddsForBookmaker":{"__typename":"EventLiveOddsOverview","shouldUpdate":false,"subscriptionSu
- odds_ODDS_EVENT_PREMATCH_EXTENDED_ope2_HOME_AWAY -> HTTP 200, 99 car., bet365/id: False
    > {"data":{"findPrematchOddsForBookmaker":null},"extensions":{"significantFeedTimestamp":1796053622}}
- odds_ODDS_EVENT_PREMATCH_EXTENDED_ope2_OVER_UNDER -> HTTP 200, 99 car., bet365/id: False
    > {"data":{"findPrematchOddsForBookmaker":null},"extensions":{"significantFeedTimestamp":1796053626}}
## 3. Prove feed pagine stagione (firma SW9D1eZo)
- feed con eventi trovati: 0 su 19 richieste per host