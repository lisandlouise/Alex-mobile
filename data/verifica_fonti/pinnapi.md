# Verifica pinnapi - 2026-12-03 09:57 UTC
- /kit/v1/prematch/fixtures?sport_id=3 (basket): HTTP 200, 513145 byte
- intestazioni utili: nessuna
- chiavi principali: ['sport_id', 'sport_name', 'last', 'last_call', 'events', 'stale', 'last_change']; last=840596 last_call=840596
- partite di basket totali: 214, campionati: 70
- campionati con 'NBA' nel nome: {'NBA': 3}
- partite NBA: 3
  1641196358 | Miami Heat - Washington Wizards | 2026-12-04T00:40:00Z | periodi ['num_0'] | ML 1.2237/4.53 | spread 11 linee | totali 11 linee | tipo prematch stato None
  1641196356 | Chicago Bulls - Cleveland Cavaliers | 2026-12-04T01:00:00Z | periodi ['num_0'] | ML 2.37/1.6452 | spread 11 linee | totali 11 linee | tipo prematch stato None
  1641196359 | Portland Trail Blazers - Utah Jazz | 2026-12-04T03:00:00Z | periodi ['num_0'] | ML 1.2404/4.32 | spread 11 linee | totali 11 linee | tipo prematch stato None
- periodi del primo evento e loro descrizione: {'num_0': 'Game'}
- esempio spreads (11 linee): ('1', {'hdp': 1, 'home': 2.33, 'away': 1.6494, 'max': 3000})
- esempio totals (11 linee): ('236', {'points': 236, 'over': 1.7937, 'under': 2.08, 'max': 2000})
- campi del periodo 0: ['description', 'meta', 'money_line', 'number', 'spreads', 'status', 'team_total', 'team_totals', 'totals']; meta: {'number': 0, 'max_spread': 3000, 'max_total': 2000, 'max_money_line': 2000, 'max_team_total': 500, 'home_score': None, 'away_score': None}
- campi dell'evento: ['away', 'event_id', 'event_type', 'home', 'is_have_odds', 'is_have_periods', 'last', 'league_id', 'league_name', 'live_mode', 'live_status_id', 'p_sport', 'p_sport_id', 'parent_id', 'period_results', 'periods', 'quarter', 'sport_id', 'start_ts', 'starts', 'state', 'time_remaining_in_qtr']
- /kit/v1/prematch/lines?event_id=1641196356: HTTP 200, 2374 byte; chiavi: ['event_id', 'sport_id', 'market_type', 'periods', 'children']
- /health: HTTP 200 {"status":"healthy","source":"none","live_write_age_ms":814,"events_in_store":26,"version":779656,"ws_messages":0,"rest_
Richieste usate: 3