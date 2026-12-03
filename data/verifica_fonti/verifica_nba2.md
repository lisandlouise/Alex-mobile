# Verifica 2: giocatori e infortuni - 2026-12-03 23:02 UTC

## A. CDN NBA con intestazioni da browser
- calendario del giorno: 403, 445 B, estratto: <HTML><HEAD> <TITLE>Access Denied</TITLE> </HEAD><BODY> <H1>Access Denied</H1> You don't have permission to access "http&#58;&#47;&#47;cdn&#46;nba&#

## B. ESPN (API pubbliche non ufficiali)
- calendario oggi: 200, 63279 B, partite 3
- calendario 2026-12-01: 200, 191533 B, partite 8
  esempio: IND @ CLE (id 401910068), stato Final
- box score summary?event=401910068: 200, 414051 B
  sezioni: againstTheSpread, article, boxscore, broadcasts, format, gameInfo, header, injuries, leaders, meta, news, odds, pickcenter, plays, seasonseries, standings, videos, wallclockAvailable, winprobability
  giocatori squadra 1: 12; colonne: MIN, PTS, FG, 3PT, FT, REB, AST, TO, STL, BLK, OREB, DREB, PF, +/-
  esempio: Pascal Siakam ['33', '38', '17-23', '3-6', '1-1', '2', '4', '1', '1', '0', '1', '1', '1', '+23']
ERRORE:
Traceback (most recent call last):
  File "/home/runner/work/Alex-mobile/Alex-mobile/verifica_nba2.py", line 114, in <module>
    main()
  File "/home/runner/work/Alex-mobile/Alex-mobile/verifica_nba2.py", line 75, in main
    log("  infortuni nel summary: %s" % snip(json.dumps(d["injuries"]), 300))
                                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/runner/work/Alex-mobile/Alex-mobile/verifica_nba2.py", line 31, in snip
    return re.sub(r"\s+", " ", b[:n].decode("utf-8", "replace"))
                               ^^^^^^^^^^^^
AttributeError: 'str' object has no attribute 'decode'. Did you mean: 'encode'?
