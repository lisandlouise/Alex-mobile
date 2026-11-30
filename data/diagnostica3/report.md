# Diagnostica 3 - 2026-11-30 13:01 UTC
- pagina partita: HTTP 200, 314715 caratteri
## 1. Parametri della pagina stagione
- HTTP 200, 420200 caratteri
- parametri di contesto: [('sportId', '3'), ('sport', 'basketball'), ('tournament', 'IBmris38'), ('country', 'US'), ('sportId', 'null'), ('tournamentId', 'OIo52B5b'), ('tournament_id', 'IBmris38'), ('country_id', '200'), ('sport_name', 'basketball'), ('seasonId', '187'), ('stageName', 'null'), ('sport_id', '3'), ('country', '10'), ('country', '1000'), ('sport_page', 'false'), ('tournament_template', '2'), ('stage_time', '10'), ('stage_time', '20'), ('stage_time', '15'), ('league', '19'), ('sports', '37'), ('country', '40'), ('tournament', 'OIo52B5b'), ('tournamentStage', 'MHnOejlI'), ('countryId', '200')]
## 2. Codice JavaScript
- file JS analizzati: 160
- costanti con ODDS/BETTING/BOOKMAKER/COMPARISON: 28 (consts.txt)
  FROM_H2H_ODDS=h2h
  FROM_PREMATCH_ODDS=detail
  LEAGUE_PAGE_SINGLE_EVENT_PREMATCH_ODDS_QUERY=lpsepo
  ODDS=ODDS
  ODDSINDEXES_EACH_WAY_HANDICAP=XI
  ODDSINDEXES_ODDS_02_PREVIOUS=YE
  ODDSINDEXES_ODDS_0_PREVIOUS=YB
  ODDSINDEXES_ODDS_1=XA
  ODDSINDEXES_ODDS_10_PREVIOUS=YD
  ODDSINDEXES_ODDS_1_PREVIOUS=YA
  ODDSINDEXES_ODDS_2=XC
  ODDSINDEXES_ODDS_2_PREVIOUS=YC
  ODDSINDEXES_ODDS_AH1=XF
  ODDSINDEXES_ODDS_AH1_PREVIOUS=YF
  ODDSINDEXES_ODDS_AH2=XG
  ODDSINDEXES_ODDS_AH2_PREVIOUS=YG
  ODDSINDEXES_ODDS_ML1=XL
  ODDSINDEXES_ODDS_ML1_PREVIOUS=YL
  ODDSINDEXES_ODDS_ML2=XM
  ODDSINDEXES_ODDS_ML2_PREVIOUS=YM
  ODDSINDEXES_ODDS_OU1_PREVIOUS=YI
  ODDSINDEXES_ODDS_OU2_PREVIOUS=YJ
  ODDS_PREVIEW=ODDS_PREVIEW
- scope scommessa trovati: [('FIRST_HALF', '1hf'), ('FIRST_PERIOD', '1per'), ('FIRST_QUARTER', '1qrt'), ('FIRST_SET', 'set1'), ('FULL_TIME', 'ft'), ('HOME_AWAY', 'moneyline'), ('HOME_DRAW_AWAY', '1x2'), ('ODD_OR_EVEN', 'oddeven'), ('SECOND_HALF', '2hf'), ('SECOND_SET', 'set2')]
## 3. Prove richieste quote (evento 2gerMVzq, bookmaker 419)
- ID candidati: [('FROM_H2H_ODDS', 'h2h'), ('FROM_PREMATCH_ODDS', 'detail'), ('LEAGUE_PAGE_SINGLE_EVENT_PREMATCH_ODDS_QUERY', 'lpsepo')]
- odds_FROM_H2H_ODDS_h2h_A -> HTTP 404, 548 car., id/bet365: False
    > <html> <head><title>404 Not Found</title></head> <body> <center><h1>404 Not Found</h1></center> <hr><center>nginx</center> </body> </html> <!-- a padding to disable MSIE and Chrome friendly error page --> <!-- a padding 
- odds_FROM_H2H_ODDS_h2h_B -> HTTP 404, 548 car., id/bet365: False
    > <html> <head><title>404 Not Found</title></head> <body> <center><h1>404 Not Found</h1></center> <hr><center>nginx</center> </body> </html> <!-- a padding to disable MSIE and Chrome friendly error page --> <!-- a padding 
- live400_FROM_H2H_ODDS_h2h_A -> HTTP 404, 548 car., id/bet365: False
    > <html> <head><title>404 Not Found</title></head> <body> <center><h1>404 Not Found</h1></center> <hr><center>nginx</center> </body> </html> <!-- a padding to disable MSIE and Chrome friendly error page --> <!-- a padding 
- live400_FROM_H2H_ODDS_h2h_B -> HTTP 404, 548 car., id/bet365: False
    > <html> <head><title>404 Not Found</title></head> <body> <center><h1>404 Not Found</h1></center> <hr><center>nginx</center> </body> </html> <!-- a padding to disable MSIE and Chrome friendly error page --> <!-- a padding 
- odds_FROM_PREMATCH_ODDS_detail_A -> HTTP 404, 548 car., id/bet365: False
    > <html> <head><title>404 Not Found</title></head> <body> <center><h1>404 Not Found</h1></center> <hr><center>nginx</center> </body> </html> <!-- a padding to disable MSIE and Chrome friendly error page --> <!-- a padding 
- odds_FROM_PREMATCH_ODDS_detail_B -> HTTP 404, 548 car., id/bet365: False
    > <html> <head><title>404 Not Found</title></head> <body> <center><h1>404 Not Found</h1></center> <hr><center>nginx</center> </body> </html> <!-- a padding to disable MSIE and Chrome friendly error page --> <!-- a padding 
- live400_FROM_PREMATCH_ODDS_detail_A -> HTTP 404, 548 car., id/bet365: False
    > <html> <head><title>404 Not Found</title></head> <body> <center><h1>404 Not Found</h1></center> <hr><center>nginx</center> </body> </html> <!-- a padding to disable MSIE and Chrome friendly error page --> <!-- a padding 
- live400_FROM_PREMATCH_ODDS_detail_B -> HTTP 404, 548 car., id/bet365: False
    > <html> <head><title>404 Not Found</title></head> <body> <center><h1>404 Not Found</h1></center> <hr><center>nginx</center> </body> </html> <!-- a padding to disable MSIE and Chrome friendly error page --> <!-- a padding 
- odds_LEAGUE_PAGE_SINGLE_EVENT_PREMATCH_ODDS_QUERY_lpsepo_A -> HTTP 404, 16 car., id/bet365: False
    > Query not stored
- odds_LEAGUE_PAGE_SINGLE_EVENT_PREMATCH_ODDS_QUERY_lpsepo_B -> HTTP 404, 16 car., id/bet365: False
    > Query not stored
- live400_LEAGUE_PAGE_SINGLE_EVENT_PREMATCH_ODDS_QUERY_lpsepo_A -> HTTP 400, 263 car., id/bet365: False
    > <!DOCTYPE html> <html> <head> <title>400 Bad Request.</title> </head> <body> <h1>Error 400 Bad Request.</h1> <p>Bad Request.</p> <h3>Guru Meditation:</h3> <p>XID: 1114032458</p> <hr> <p>Varnish Cache server</p> </body> <
- live400_LEAGUE_PAGE_SINGLE_EVENT_PREMATCH_ODDS_QUERY_lpsepo_B -> HTTP 400, 263 car., id/bet365: False
    > <!DOCTYPE html> <html> <head> <title>400 Bad Request.</title> </head> <body> <h1>Error 400 Bad Request.</h1> <p>Bad Request.</p> <h3>Guru Meditation:</h3> <p>XID: 1093567413</p> <hr> <p>Varnish Cache server</p> </body> <
- richieste con risposta utile: []