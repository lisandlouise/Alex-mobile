# Verifica 2: giocatori e infortuni - 2026-12-03 23:05 UTC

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
  infortuni nel summary: [{"team": {"id": "5", "uid": "s:40~l:46~t:5", "displayName": "Cleveland Cavaliers", "abbreviation": "CLE", "links": [{"href": "https://www.espn.com/nba/team/_/name/cle/cleveland-cavaliers", "text": "Clubhouse"}, {"href": "https://www.espn.com/nba/team/schedule/_/name/cle", "text": "Schedule"}], "log
- injuries: 200, 1147705 B
  chiavi: timestamp, status, season, injuries
  squadra 1: Atlanta Hawks, 4 infortunati
  esempio: {"id": "539622", "longComment": "Newell suffered the toe injury in the Nov. 4 win over Washington and is now set to miss an extended period. With Mouhamed Gueye (foot) expected to miss at least three more weeks, Aaron Wiggins and Corey Kispert could see a slight bump in minutes moving forward.", "shortComment": "Newell underwent surgery Tuesday for a plantar plate tear in his left great toe, and he will be re-evaluated in approximately four months, Brad Rowland of the Locked On Podcast Network r

## C. Feed Diretta (stesso accesso del collector)
- partita di prova: Ei7tmKdd (Los Angeles Clippers-Minnesota Timberwolves)
- df_lu_1_: 200, 1 B, parole chiave: nessuna
  estratto: 0
- df_st_1_: 200, 4366 B, parole chiave: punti,rimbalz
  estratto: SE÷Partita¬~SF÷Canestri¬~SG÷Canestri Tentati¬SH÷86¬SI÷89¬~SG÷Canestri Realizzati¬SH÷39¬SI÷42¬~SG÷% al Tiro¬SH÷45.35%¬SI÷47.19%¬~SG÷Tiri da 2 Tentati¬SH÷53¬SI÷57¬~SG÷Tiri da 2 Realizzati¬SH÷23¬SI÷27¬~SG÷% al Tiro da 2 Punti¬SH÷43.4%¬SI÷47.37%¬~SG÷Tiri da 3 Tentati¬SH÷33¬SI÷32¬~SG÷Tiri da 3 Realizzati
- df_su_1_: 200, 418 B, parole chiave: nessuna
  estratto: AC÷3¬BA÷36¬BB÷19¬~BC÷37¬BD÷31¬~BE÷26¬BF÷42¬~BG÷23¬BH÷32¬~MIT÷REF¬MIV÷Maddox T.¬MIT÷RCO¬MIV÷200¬MIT÷RTY¬MIV÷23¬MIT÷RCC¬MIV÷Usa¬MIT÷REF¬MIV÷Dagher M.¬MIT÷RCO¬MIV÷200¬MIT÷RTY¬MIV÷23¬MIT÷RCC¬MIV÷Usa¬MIT÷REF¬MIV÷Ransom P.¬MIT÷RCO¬MIV÷200¬MIT÷RTY¬MIV÷23¬MIT÷RCC¬MIV÷Usa¬MIT÷VEN¬MIV÷Intuit Dome¬MIT÷TWN¬MIV÷
- df_sui_1_: 200, 467 B, parole chiave: nessuna
  estratto: AC÷1 Quarto¬IG÷36¬IH÷19¬~AC÷2 Quarto¬IG÷37¬IH÷31¬~AC÷3 Quarto¬IG÷26¬IH÷42¬~AC÷4 Quarto¬IG÷23¬IH÷32¬~MIT÷REF¬MIV÷Maddox T.¬MIT÷RCO¬MIV÷200¬MIT÷RTY¬MIV÷23¬MIT÷RCC¬MIV÷Usa¬MIT÷REF¬MIV÷Dagher M.¬MIT÷RCO¬MIV÷200¬MIT÷RTY¬MIV÷23¬MIT÷RCC¬MIV÷Usa¬MIT÷REF¬MIV÷Ransom P.¬MIT÷RCO¬MIV÷200¬MIT÷RTY¬MIV÷23¬MIT÷RCC¬M
- df_ps_1_: 200, 7 B, parole chiave: nessuna
  estratto: A1÷¬~
- df_pl_1_: 200, 1 B, parole chiave: nessuna
  estratto: 0
- df_mh_1_: 200, 4595 B, parole chiave: nessuna
  estratto: HA÷1 Quarto¬HB÷Punto per Punto (+ vantaggio della squadra in testa)¬~HC÷3¬HE÷0¬HI÷3¬HK÷1¬~HC÷4¬HE÷0¬HI÷4¬HK÷1¬~HC÷5¬HE÷0¬HI÷5¬HK÷1¬~HC÷5¬HE÷2¬HI÷3-¬HK÷2¬~HC÷5¬HE÷4¬HI÷1-¬HK÷2¬~HC÷5¬HE÷6¬HJ÷1¬HK÷2¬~HC÷6¬HE÷6¬HK÷1¬~HC÷7¬HE÷6¬HI÷1¬HK÷1¬~HC÷10¬HE÷6¬HI÷4¬HK÷1¬~HC÷11¬HE÷6¬HI÷5¬HK÷1¬~HC÷12¬HE÷6¬HI÷6¬HK÷1¬~
- df_hh_1_: 200, 112878 B, parole chiave: nessuna
  estratto: SA÷3¬~KA÷Totale¬IS÷¬~KB÷Ultimi Incontri: Los Angeles Clippers¬~KC÷1796268600¬KP÷Ei7tmKdd¬KF÷NBA¬AC÷3¬KG÷200¬KH÷USA¬KI÷NBA¬UQ÷vPeTYlqm¬UO÷KjBIVQcI¬KJ÷Los Angeles Clippers¬UE÷los-angeles-clippers¬FH÷Los Angeles Clippers¬FJ÷¬KK÷*Minnesota Timberwolves¬UG÷minnesota-timberwolves¬FK÷Minnesota Timberwolves
