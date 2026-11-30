# Diagnostica Diretta.it - 2026-11-30 11:45 UTC
- partita di prova: https://www.diretta.it/partita/basket/detroit-pistons-UcjMRj6J/orlando-magic-QZMS36Dn/?mid=2gerMVzq (event id 2gerMVzq)
## 1. Pagina partita
- HTTP 200, 314714 caratteri
- 'pq_graphql': 4 occorrenze
- 'lsapp.eu': 4 occorrenze
- '_hash': 1 occorrenze
- 'x-fsign': 0 occorrenze
- 'fsign': 0 occorrenze
- 'projectId': 6 occorrenze
- 'geoIp': 29 occorrenze
- 'initialFeeds': 0 occorrenze
- 'bookmaker': 1405 occorrenze
- 'Bet365': 3 occorrenze
- 'bet365': 66 occorrenze
- script esterni: 36
## 2. Bundle JavaScript (ricerca richieste quote e feed)
- https://cdn.cookielaw.org/scripttemplates/otSDKStub.js -> HTTP 200, 60277 caratteri
- https://www.diretta.it/x/js/browsercompatibility_5.js -> HTTP 200, 1131 caratteri
- https://www.diretta.it/x/js/translations-livetable.400.9330f14f.js -> HTTP 200, 89611 caratteri
- https://www.diretta.it/x/js/translations-myteamsmenu.400.d5daf07a.js -> HTTP 200, 209 caratteri
- https://www.diretta.it/x/js/translations-headermenu.400.e913e9fd.js -> HTTP 200, 10177 caratteri
- https://www.diretta.it/x/js/translations-headerpromobar.400.9204cc56.js -> HTTP 200, 708 caratteri
- https://www.diretta.it/res/_fs/build/runtime.BvRk9ki.js -> HTTP 200, 0 caratteri
- https://www.diretta.it/res/_fs/build/constants.qjLjYde.js -> HTTP 200, 63255 caratteri
- https://www.diretta.it/res/_fs/build/loader.CIa_rIM.js -> HTTP 200, 13829 caratteri
- https://www.diretta.it/res/_fs/build/myTeamsMenu.Wkx2SNv.js -> HTTP 200, 9515 caratteri
- https://www.diretta.it/x/js/translations-detail.400.be4500fa.js -> HTTP 200, 48835 caratteri
- https://www.diretta.it/x/js/translations-standings.400.504281bb.js -> HTTP 200, 3245 caratteri
- https://www.diretta.it/res/_fs/build/framework.RcxnFAG.js -> HTTP 200, 46479 caratteri
- https://www.diretta.it/res/_fs/build/core-js.DhtGSBP.js -> HTTP 200, 130969 caratteri
- https://www.diretta.it/x/js/core_400_2326000000.js -> HTTP 200, 162875 caratteri
- https://www.diretta.it/x/js/core_legacy_400_2326000000.js -> HTTP 200, 89386 caratteri
- https://www.diretta.it/res/_fs/build/adBlockPlus.CAfyglk.js -> HTTP 200, 539 caratteri
- https://www.diretta.it/res/_fs/build/internalTools.CBH_ktx.js -> HTTP 200, 945 caratteri
- https://www.diretta.it/res/_fs/build/initBannerHandler.fdWnp6Z.js -> HTTP 200, 582 caratteri
- https://www.diretta.it/res/_fs/build/modules.D5yKO3u.js -> HTTP 200, 72961 caratteri
- https://www.diretta.it/res/_fs/build/serviceStatusBox.DuHgTo3.js -> HTTP 200, 507 caratteri
- https://www.diretta.it/res/_fs/build/detail.0kdNYFS.js -> HTTP 200, 658772 caratteri
- https://www.diretta.it/res/_fs/build/myLeaguesMenu.gUKzJ-Q.js -> HTTP 200, 9819 caratteri
- https://www.diretta.it/res/_fs/build/mainPageScripts.DWFn6qa.js -> HTTP 200, 1205 caratteri
- https://www.diretta.it/res/_fs/build/leftMenuCategory.nJBdV4o.js -> HTTP 200, 10884 caratteri
- nomi di query con 'Odds' trovati: ['fetchOddsComparisonFsdsFeed', 'findLiveOddsForBookmaker', 'findOddsByEventId', 'findPrematchOddsForBookmaker', 'getDetailSummaryOddsFormFeed', 'getDetailSummaryOddsFormQuery', 'getGeoOddsComparisonSettings', 'getHasOddsBetslip', 'getLiveOddsBettingTypeMenu', 'getLiveOddsFsdsUdpater', 'getLiveOddsOutcomeUrl', 'getLiveOddsUpdateQuery', 'getOddsBettingTypes', 'getOddsComparisonDefaultBettingType', 'getOddsComparisonDefaultScopeType', 'getOddsComparisonFsdsFeed', 'getOddsComparisonSubTabNames', 'getOddsComparisonTabNames', 'getOddsFormat', 'getOddsFormatList', 'getOddsQuery', 'getOddsStatusUpdater', 'getPrematchOddsBettingTypeMenu', 'getPrematchOddsBettingTypes', 'getPrematchOddsExtendedQuery', 'getPrematchOddsFeed', 'getPrematchOddsFeedUpdater', 'getPrematchOddsFsdsFeed', 'getWinningOddsEvaluator']
- valori _hash trovati: nessuno
## 3. Prove sull'endpoint quote (ipotesi, da verificare)
- _hash=oce -> HTTP 400, 263 caratteri, 'bet365' presente: False
    > <!DOCTYPE html> <html>   <head>     <title>400 Bad Request.</title>   </head>   <body>     <h1>Error 400 Bad Request.</h1>     <p>Bad Request.</p>     <h3>Guru Meditation:</h3>     <p>XID: 1665481391</p>     <hr>     <p>Varnish Cache server</p>   </body> </html> 
## 4. Pagine storiche e archivio stagioni
- /basket/usa/nba/archivio/ -> HTTP 200, 517218 caratteri
- link stagioni/pagine NBA trovati: 11
    /basket/usa/nba-cup/
    /basket/usa/nba-g-league/
    /basket/usa/nba-las-vegas-summer-league/
    /basket/usa/nba-salt-lake-city-summer-league/
    /basket/usa/nba/
    /basket/usa/nba/archivio/
    /basket/usa/nba/calendario/
    /basket/usa/nba/classifiche/
    /basket/usa/nba/news/
    /basket/usa/nba/quote/
    /basket/usa/nba/risultati/
### /basket/usa/nba/risultati/
- URL: https://www.diretta.it/basket/usa/nba/risultati/
- HTTP 200, 521680 caratteri
- feed iniziali trovati: ['summary-fixtures', 'summary-results']
- allEventsCount: 362
- allEventsCount: 926
- allEventsCount: 362
- allEventsCount: 926
- record evento (AA÷): 278
- intervallo date (UTC): 2026-11-15 00:00 -> 2026-12-20 21:00
- esempio campi: {"AA": "lUqptiSE", "AD": "1796004000", "ADE": "1796004000", "AB": "3", "CR": "3", "AC": "3", "CX": "Sacramento Kings", "RW": "0", "AX": "1", "AO": "1796012759", "BW": "0", "BX": "-1", "WL": "", "WM": "SAC", "PX": "CvwE1OCB", "AE": "Sacramento Kings", "FH": "Sacramento Kings", "JA": "r1fmTT4b", "WU": "sacramento-kings", "GRA": "0", "AG": "98", "AT": "98", "BA": "27", "BC": "20", "BE": "23", "BG": "28", "OA": "6DnmN986-UPll9Lyj.png", "WN": "MIN", "PY": "KjBIVQcI", "AF": "Minnesota Timberwolves", "FK": "Minnesota Timberwolves", "JB": "GEheR7ZA", "WV": "minnesota-timberwolves", "AS": "2", "AZ": "2", "GRB": "0", "AH": "116", "AU": "116", "BB": "25", "BD": "36", "BF": "26", "BH": "29", "OB": "bNkuOd86-SOpXzs4D.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}"}
- esempio campi: {"AA": "dzcbImz8", "AD": "1796002200", "ADE": "1796002200", "AB": "3", "CR": "3", "AC": "3", "CX": "Golden State Warriors", "RW": "0", "AX": "1", "AO": "1796010369", "BW": "0", "BX": "-1", "WL": "", "WM": "GSW", "PX": "SxUtXqch", "AE": "Golden State Warriors", "FH": "Golden State Warriors", "JA": "pCBVAnkU", "WU": "golden-state-warriors", "AS": "1", "AZ": "1", "GRA": "0", "AG": "105", "AT": "105", "BA": "22", "BC": "28", "BE": "30", "BG": "25", "OA": "jLhKbSne-pfzjG61O.png", "WN": "LAC", "PY": "vPeTYlqm", "AF": "Los Angeles Clippers", "FK": "Los Angeles Clippers", "JB": "zyiuVkzn", "WV": "los-angeles-clippers", "GRB": "0", "AH": "103", "AU": "103", "BB": "31", "BD": "28", "BF": "25", "BH": "19", "OB": "jJgC6dAN-dhz9Qt1I.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}"}
- esempio campi: {"AA": "2gerMVzq", "AD": "1795993200", "ADE": "1795993200", "AB": "3", "CR": "3", "AC": "3", "CX": "Detroit Pistons", "RW": "0", "AX": "1", "AO": "1796002558", "BW": "0", "BX": "-1", "WL": "", "WM": "DET", "PX": "UcjMRj6J", "AE": "Detroit Pistons", "FH": "Detroit Pistons", "JA": "QN8aICjt", "WU": "detroit-pistons", "GRA": "0", "AG": "101", "AT": "101", "BA": "18", "BC": "34", "BE": "23", "BG": "26", "OA": "G6CnZjgT-xrW85HXg.png", "WN": "ORL", "PY": "QZMS36Dn", "AF": "Orlando Magic", "FK": "Orlando Magic", "JB": "by77GjLh", "WV": "orlando-magic", "AS": "2", "AZ": "2", "GRB": "0", "AH": "108", "AU": "108", "BB": "29", "BD": "23", "BF": "29", "BH": "27", "OB": "lMTx9oXH-l0jb3WKi.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}"}
### /basket/usa/nba/calendario/
- URL: https://www.diretta.it/basket/usa/nba/calendario/
- HTTP 200, 524290 caratteri
- feed iniziali trovati: ['summary-fixtures', 'summary-results']
- allEventsCount: 362
- allEventsCount: 926
- allEventsCount: 362
- allEventsCount: 926
- record evento (AA÷): 278
- intervallo date (UTC): 2026-11-15 00:00 -> 2026-12-20 21:00
- esempio campi: {"AA": "lUqptiSE", "AD": "1796004000", "ADE": "1796004000", "AB": "3", "CR": "3", "AC": "3", "CX": "Sacramento Kings", "RW": "0", "AX": "1", "AO": "1796012759", "BW": "0", "BX": "-1", "WL": "", "WM": "SAC", "PX": "CvwE1OCB", "AE": "Sacramento Kings", "FH": "Sacramento Kings", "JA": "r1fmTT4b", "WU": "sacramento-kings", "GRA": "0", "AG": "98", "AT": "98", "BA": "27", "BC": "20", "BE": "23", "BG": "28", "OA": "6DnmN986-UPll9Lyj.png", "WN": "MIN", "PY": "KjBIVQcI", "AF": "Minnesota Timberwolves", "FK": "Minnesota Timberwolves", "JB": "GEheR7ZA", "WV": "minnesota-timberwolves", "AS": "2", "AZ": "2", "GRB": "0", "AH": "116", "AU": "116", "BB": "25", "BD": "36", "BF": "26", "BH": "29", "OB": "bNkuOd86-SOpXzs4D.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}"}
- esempio campi: {"AA": "dzcbImz8", "AD": "1796002200", "ADE": "1796002200", "AB": "3", "CR": "3", "AC": "3", "CX": "Golden State Warriors", "RW": "0", "AX": "1", "AO": "1796010369", "BW": "0", "BX": "-1", "WL": "", "WM": "GSW", "PX": "SxUtXqch", "AE": "Golden State Warriors", "FH": "Golden State Warriors", "JA": "pCBVAnkU", "WU": "golden-state-warriors", "AS": "1", "AZ": "1", "GRA": "0", "AG": "105", "AT": "105", "BA": "22", "BC": "28", "BE": "30", "BG": "25", "OA": "jLhKbSne-pfzjG61O.png", "WN": "LAC", "PY": "vPeTYlqm", "AF": "Los Angeles Clippers", "FK": "Los Angeles Clippers", "JB": "zyiuVkzn", "WV": "los-angeles-clippers", "GRB": "0", "AH": "103", "AU": "103", "BB": "31", "BD": "28", "BF": "25", "BH": "19", "OB": "jJgC6dAN-dhz9Qt1I.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}"}
- esempio campi: {"AA": "2gerMVzq", "AD": "1795993200", "ADE": "1795993200", "AB": "3", "CR": "3", "AC": "3", "CX": "Detroit Pistons", "RW": "0", "AX": "1", "AO": "1796002558", "BW": "0", "BX": "-1", "WL": "", "WM": "DET", "PX": "UcjMRj6J", "AE": "Detroit Pistons", "FH": "Detroit Pistons", "JA": "QN8aICjt", "WU": "detroit-pistons", "GRA": "0", "AG": "101", "AT": "101", "BA": "18", "BC": "34", "BE": "23", "BG": "26", "OA": "G6CnZjgT-xrW85HXg.png", "WN": "ORL", "PY": "QZMS36Dn", "AF": "Orlando Magic", "FK": "Orlando Magic", "JB": "by77GjLh", "WV": "orlando-magic", "AS": "2", "AZ": "2", "GRB": "0", "AH": "108", "AU": "108", "BB": "29", "BD": "23", "BF": "29", "BH": "27", "OB": "lMTx9oXH-l0jb3WKi.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}"}
### /basket/usa/nba-2025-2026/risultati/
- URL: https://www.diretta.it/basket/usa/nba-2025-2026/risultati/
- HTTP 200, 420199 caratteri
- feed iniziali trovati: ['summary-fixtures', 'summary-results']
- allEventsCount: 1384
- allEventsCount: 0
- allEventsCount: 1384
- allEventsCount: 0
- record evento (AA÷): 134
- intervallo date (UTC): 2026-04-10 23:00 -> 2026-06-14 00:30
- esempio campi: {"AA": "pnOhtTOH", "AD": "1781397000", "ADE": "1781397000", "AB": "3", "CR": "3", "AC": "3", "CX": "San Antonio Spurs", "ER": "Finale", "RW": "0", "AX": "1", "AO": "1781407783", "BW": "0", "BX": "-1", "WL": "", "WN": "NYK", "PY": "WCNO4nbt", "AF": "New York Knicks", "FK": "New York Knicks", "JB": "bywGnpYN", "WV": "new-york-knicks", "AS": "2", "AZ": "2", "BZ": "2", "GRB": "0", "AH": "94", "AU": "94", "BB": "13", "BD": "24", "BF": "28", "BH": "29", "OB": "IXahYvle-I30Q0K9l.png", "WM": "SAS", "PX": "IwmkErSH", "AE": "San Antonio Spurs", "FH": "San Antonio Spurs", "JA": "jBZ7l63B", "WU": "san-antonio-spurs", "GRA": "0", "AG": "90", "AT": "90", "BA": "23", "BC": "19", "BE": "30", "BG": "18", "OA": "0l5OxLS0-SrHHDGUm.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}", "AM": "New York Knicks vince la serie 4-1."}
- esempio campi: {"AA": "Y957llqg", "AD": "1781137800", "ADE": "1781137800", "AB": "3", "CR": "3", "AC": "3", "CX": "New York Knicks", "ER": "Finale", "RW": "0", "AX": "1", "AO": "1781148947", "BW": "0", "BX": "-1", "WL": "", "WM": "NYK", "PX": "WCNO4nbt", "AE": "New York Knicks", "FH": "New York Knicks", "JA": "QmlirN2k", "WU": "new-york-knicks", "AS": "1", "AZ": "1", "GRA": "0", "AG": "107", "AT": "107", "BA": "22", "BC": "27", "BE": "26", "BG": "32", "OA": "IXahYvle-I30Q0K9l.png", "WN": "SAS", "PY": "IwmkErSH", "AF": "San Antonio Spurs", "FK": "San Antonio Spurs", "JB": "f5cLmquS", "WV": "san-antonio-spurs", "GRB": "0", "AH": "106", "AU": "106", "BB": "41", "BD": "35", "BF": "14", "BH": "16", "OB": "0l5OxLS0-SrHHDGUm.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}", "AM": "New York Knicks avanti nella serie 3-1."}
- esempio campi: {"AA": "0d7ajAEt", "AD": "1780965000", "ADE": "1780965000", "AB": "3", "CR": "3", "AC": "3", "CX": "New York Knicks", "ER": "Finale", "RW": "0", "AX": "1", "AO": "1780975821", "BW": "0", "BX": "-1", "WL": "", "WM": "NYK", "PX": "WCNO4nbt", "AE": "New York Knicks", "FH": "New York Knicks", "JA": "MiaDk5AF", "WU": "new-york-knicks", "GRA": "0", "AG": "111", "AT": "111", "BA": "22", "BC": "42", "BE": "27", "BG": "20", "OA": "IXahYvle-I30Q0K9l.png", "WN": "SAS", "PY": "IwmkErSH", "AF": "San Antonio Spurs", "FK": "San Antonio Spurs", "JB": "Gfd5iRu3", "WV": "san-antonio-spurs", "AS": "2", "AZ": "2", "GRB": "0", "AH": "115", "AU": "115", "BB": "33", "BD": "24", "BF": "35", "BH": "23", "OB": "0l5OxLS0-SrHHDGUm.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}", "AM": "New York Knicks avanti nella serie 2-1."}
### /basket/usa/nba-2024-2025/risultati/
- URL: https://www.diretta.it/basket/usa/nba-2024-2025/risultati/
- HTTP 200, 419543 caratteri
- feed iniziali trovati: ['summary-fixtures', 'summary-results']
- allEventsCount: 1386
- allEventsCount: 0
- allEventsCount: 1386
- allEventsCount: 0
- record evento (AA÷): 133
- intervallo date (UTC): 2025-04-11 23:00 -> 2025-06-23 00:00
- esempio campi: {"AA": "YasLoKTi", "AD": "1750636800", "ADE": "1750636800", "AB": "3", "CR": "3", "AC": "3", "CX": "Oklahoma City Thunder", "ER": "Finale", "RW": "0", "AX": "1", "AO": "1750646960", "BW": "0", "BX": "-1", "WL": "", "WN": "IND", "PY": "YPohMUTt", "AF": "Indiana Pacers", "FK": "Indiana Pacers", "JB": "h45b6eM0", "WV": "indiana-pacers", "GRB": "0", "AH": "91", "AU": "91", "BB": "22", "BD": "26", "BF": "20", "BH": "23", "OB": "fRvvRwQq-OGagz1v1.png", "WM": "OKC", "PX": "0fHFHEWD", "AE": "Oklahoma City Thunder", "FH": "Oklahoma City Thunder", "JA": "6m7j8Hil", "WU": "oklahoma-city-thunder", "AS": "1", "AZ": "1", "BY": "2", "GRA": "0", "AG": "103", "AT": "103", "BA": "25", "BC": "22", "BE": "34", "BG": "22", "OA": "KvT52V5k-4zc22IQb.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}", "AM": "Oklahoma City Thunder vince la serie 4-3."}
- esempio campi: {"AA": "O8I9XglL", "AD": "1750379400", "ADE": "1750379400", "AB": "3", "CR": "3", "AC": "3", "CX": "Indiana Pacers", "ER": "Finale", "RW": "0", "AX": "1", "AO": "1750389099", "BW": "0", "BX": "-1", "WL": "", "WM": "IND", "PX": "YPohMUTt", "AE": "Indiana Pacers", "FH": "Indiana Pacers", "JA": "xrd2Qyn1", "WU": "indiana-pacers", "AS": "1", "AZ": "1", "GRA": "0", "AG": "108", "AT": "108", "BA": "28", "BC": "36", "BE": "26", "BG": "18", "OA": "fRvvRwQq-OGagz1v1.png", "WN": "OKC", "PY": "0fHFHEWD", "AF": "Oklahoma City Thunder", "FK": "Oklahoma City Thunder", "JB": "UHhfScHl", "WV": "oklahoma-city-thunder", "GRB": "0", "AH": "91", "AU": "91", "BB": "25", "BD": "17", "BF": "18", "BH": "31", "OB": "KvT52V5k-4zc22IQb.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}", "AM": "Serie in parità 3-3."}
- esempio campi: {"AA": "vwOOlokg", "AD": "1750120200", "ADE": "1750120200", "AB": "3", "CR": "3", "AC": "3", "CX": "Oklahoma City Thunder", "ER": "Finale", "RW": "0", "AX": "1", "AO": "1750130289", "BW": "0", "BX": "-1", "WL": "", "WN": "IND", "PY": "YPohMUTt", "AF": "Indiana Pacers", "FK": "Indiana Pacers", "JB": "QwRTCy8D", "WV": "indiana-pacers", "GRB": "0", "AH": "109", "AU": "109", "BB": "22", "BD": "23", "BF": "34", "BH": "30", "OB": "fRvvRwQq-OGagz1v1.png", "WM": "OKC", "PX": "0fHFHEWD", "AE": "Oklahoma City Thunder", "FH": "Oklahoma City Thunder", "JA": "IDNLEcw1", "WU": "oklahoma-city-thunder", "AS": "1", "AZ": "1", "GRA": "0", "AG": "120", "AT": "120", "BA": "32", "BC": "27", "BE": "28", "BG": "33", "OA": "KvT52V5k-4zc22IQb.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}", "AM": "Oklahoma City Thunder avanti nella serie 3-2."}
### /basket/usa/nba-2023-2024/risultati/
- URL: https://www.diretta.it/basket/usa/nba-2023-2024/risultati/
- HTTP 200, 418471 caratteri
- feed iniziali trovati: ['summary-fixtures', 'summary-results']
- allEventsCount: 1377
- allEventsCount: 0
- allEventsCount: 1377
- allEventsCount: 0
- record evento (AA÷): 131
- intervallo date (UTC): 2024-04-12 23:00 -> 2024-06-18 00:30
- esempio campi: {"AA": "dUhxW4j2", "AD": "1718670600", "ADE": "1718670600", "AB": "3", "CR": "3", "AC": "3", "CX": "Boston Celtics", "ER": "Finale", "RW": "0", "AX": "1", "AO": "1718679597", "BW": "0", "BX": "-1", "WL": "", "WN": "DAL", "PY": "YouS3mEC", "AF": "Dallas Mavericks", "FK": "Dallas Mavericks", "JB": "QNflfX1T", "WV": "dallas-mavericks", "GRB": "0", "AH": "88", "AU": "88", "BB": "18", "BD": "28", "BF": "21", "BH": "21", "OB": "21HHJ696-CG2H5Lcq.png", "WM": "BOS", "PX": "KYD9hVEm", "AE": "Boston Celtics", "FH": "Boston Celtics", "JA": "v7dtdgXG", "WU": "boston-celtics", "AS": "1", "AZ": "1", "BY": "2", "GRA": "0", "AG": "106", "AT": "106", "BA": "28", "BC": "39", "BE": "19", "BG": "20", "OA": "jaRhGsXH-0tHj7MWK.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}", "AM": "Boston Celtics vince la serie 4-1.", "AW": "1"}
- esempio campi: {"AA": "6iOfHeYI", "AD": "1718411400", "ADE": "1718411400", "AB": "3", "CR": "3", "AC": "3", "CX": "Dallas Mavericks", "ER": "Finale", "RW": "0", "AX": "1", "AO": "1718420373", "BW": "0", "BX": "-1", "WL": "", "WM": "DAL", "PX": "YouS3mEC", "AE": "Dallas Mavericks", "FH": "Dallas Mavericks", "JA": "r1GyxBX0", "WU": "dallas-mavericks", "AS": "1", "AZ": "1", "GRA": "0", "AG": "122", "AT": "122", "BA": "34", "BC": "27", "BE": "31", "BG": "30", "OA": "21HHJ696-CG2H5Lcq.png", "WN": "BOS", "PY": "KYD9hVEm", "AF": "Boston Celtics", "FK": "Boston Celtics", "JB": "zyDTwX2l", "WV": "boston-celtics", "GRB": "0", "AH": "84", "AU": "84", "BB": "21", "BD": "14", "BF": "25", "BH": "24", "OB": "jaRhGsXH-0tHj7MWK.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}", "AM": "Boston Celtics avanti nella serie 3-1.", "AW": "1"}
- esempio campi: {"AA": "YwQnJH36", "AD": "1718238600", "ADE": "1718238600", "AB": "3", "CR": "3", "AC": "3", "CX": "Dallas Mavericks", "ER": "Finale", "RW": "0", "AX": "1", "AO": "1718247553", "BW": "0", "BX": "-1", "WL": "", "WM": "DAL", "PX": "YouS3mEC", "AE": "Dallas Mavericks", "FH": "Dallas Mavericks", "JA": "v5RcqguR", "WU": "dallas-mavericks", "GRA": "0", "AG": "99", "AT": "99", "BA": "31", "BC": "20", "BE": "19", "BG": "29", "OA": "21HHJ696-CG2H5Lcq.png", "WN": "BOS", "PY": "KYD9hVEm", "AF": "Boston Celtics", "FK": "Boston Celtics", "JB": "WvOkoFAE", "WV": "boston-celtics", "AS": "2", "AZ": "2", "GRB": "0", "AH": "106", "AU": "106", "BB": "30", "BD": "20", "BF": "35", "BH": "21", "OB": "jaRhGsXH-0tHj7MWK.png", "BGS": "{\"default\":[157,188,322,372,419,467,53]}", "AM": "Boston Celtics avanti nella serie 3-0.", "AW": "1"}