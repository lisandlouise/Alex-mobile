#!/usr/bin/env python3
"""ALEX NBA: Diretta.it games/results + Bet365 match odds. No other sources."""
from __future__ import annotations
import argparse, datetime as dt, json, re, time
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import urljoin
import requests

BASE = "https://www.diretta.it"
PAGES = [BASE + "/basket/usa/nba/calendario/", BASE + "/basket/usa/nba/risultati/"]
ODDS_URL = "https://global.ds.lsapp.eu/odds/pq_graphql"
OUT = Path("data/diretta_nba.json")
ROME = ZoneInfo("Europe/Rome")
S = requests.Session()
S.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
    "Accept": "*/*", "Accept-Language": "it-IT,it;q=0.9,en;q=0.8",
    "Referer": BASE + "/", "Origin": BASE, "x-fsign": "SW9D1eZo",
})

def get(url, params=None):
    err = None
    for attempt in range(3):
        try:
            r = S.get(url, params=params, timeout=30)
            r.raise_for_status()
            return r.text
        except Exception as exc:
            err = exc
            time.sleep(attempt + 1)
    raise RuntimeError(f"Richiesta fallita {url}: {err}")

def norm(s):
    return (s or "").replace(r"\u00ac", "¬").replace(r"\u00f7", "÷").replace(r"\u007e", "~") \
        .replace(r"\u00AC", "¬").replace(r"\u00F7", "÷").replace(r"\u007E", "~").replace(r"\~", "~")

def get_feed(html, name):
    key = re.escape(name)
    patterns = [
        r"""initialFeeds\s*\[\s*['"]""" + key + r"""['"]\s*\]\s*=\s*\{[\s\S]{0,16000}?\bdata\s*:\s*\\?`([\s\S]*?)\\?`""",
        r"""['"]""" + key + r"""['"]\s*:\s*\{[\s\S]{0,16000}?\bdata\s*:\s*\\?`([\s\S]*?)\\?`""",
    ]
    for pattern in patterns:
        m = re.search(pattern, html)
        if m and "~AA÷" in norm(m.group(1)):
            return norm(m.group(1))
    # Fallback is deliberately bounded to avoid treating unrelated page text as a feed.
    m = re.search(r"(?:\\~|~)AA(?:\\u00f7|÷)", html)
    if m:
        raw = norm(html[max(0, m.start()-30000):m.start()+2500000])
        if "~AA÷" in raw:
            return raw
    return ""

def parse_feed(blob):
    events = []
    for chunk in re.split(r"(?=~AA÷)", norm(blob)):
        if not chunk.startswith("~AA÷"):
            continue
        row = {}
        for token in chunk.strip("¬").split("¬"):
            if "÷" in token:
                k, v = token.split("÷", 1)
                row.setdefault(k.lstrip("~"), v)
        if row.get("AA"):
            events.append(row)
    return events

def as_int(v):
    try: return int(v)
    except (TypeError, ValueError): return None

def make_game(e):
    epoch = as_int(e.get("AD"))
    home, away = (e.get("AE") or "").strip(), (e.get("AF") or "").strip()
    if not epoch or not home or not away: return None
    utc = dt.datetime.fromtimestamp(epoch, dt.timezone.utc)
    local = utc.astimezone(ROME)
    hs, aws = as_int(e.get("AG")), as_int(e.get("AH"))
    status = str(e.get("AB", ""))
    final = hs is not None and aws is not None and status not in ("0", "1")
    return {
        "id": str(e["AA"]), "date": local.date().isoformat(), "startTime": local.strftime("%H:%M"),
        "timezone": "Europe/Rome", "startTimeUtc": utc.isoformat(),
        "home": home, "away": away, "homeScore": hs if final else None,
        "awayScore": aws if final else None, "score": f"{hs}-{aws}" if final else "",
        "statusCode": status, "statusText": "Conclusa" if final else "Da giocare/in corso",
        "source": "Diretta.it", "sourceUrl": BASE + "/basket/usa/nba/",
        "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat()
    }

def num(v):
    try:
        if v is None or v == "": return None
        return float(str(v).replace(",", "."))
    except (ValueError, TypeError):
        return None

def odds_request(event_id):
    params = {"_hash":"oce", "eventId":event_id, "projectId":"2", "geoIpCode":"IT"}
    raw = get(ODDS_URL, params=params)
    try: obj = json.loads(raw)
    except json.JSONDecodeError as exc: raise RuntimeError(f"Risposta quote non JSON per {event_id}") from exc
    data = obj.get("data") or {}
    event = data.get("findOddsByEventId") or {}
    if not event:
        return None
    bookmaker_ids = set()
    for entry in (event.get("settings") or {}).get("bookmakers", []):
        bk = entry.get("bookmaker") or {}
        if str(bk.get("name", "")).strip().lower() == "bet365":
            bookmaker_ids.add(str(bk.get("id")))
    if not bookmaker_ids:
        return None

    markets = event.get("odds") or []
    # NBA full-game prices normally include overtime. Prefer that scope, then FULL_TIME.
    def chosen_market(kind):
        candidates = [m for m in markets if m.get("bettingType") == kind
                      and str(m.get("bookmakerId")) in bookmaker_ids]
        candidates.sort(key=lambda m: 0 if m.get("bettingScope") == "FULL_TIME_OVER_TIME" else
                        1 if m.get("bettingScope") == "FULL_TIME" else 9)
        if candidates and candidates[0].get("bettingScope") in ("FULL_TIME_OVER_TIME", "FULL_TIME"):
            return candidates[0]
        return None

    ml = chosen_market("HOME_AWAY")
    home_odd = away_odd = None
    if ml:
        for outcome in ml.get("odds") or []:
            label = str(outcome.get("type") or outcome.get("selection") or outcome.get("name") or "").lower()
            side = str(outcome.get("side") or "").lower()
            value = num(outcome.get("value"))
            if label in ("1", "home", "h") or side == "home": home_odd = value
            elif label in ("2", "away", "a") or side == "away": away_odd = value
        # Fallback to provider order only if labels are absent and exactly two prices exist.
        vals = ml.get("odds") or []
        if home_odd is None and away_odd is None and len(vals) == 2:
            home_odd, away_odd = num(vals[0].get("value")), num(vals[1].get("value"))

    totals = []
    for market in markets:
        if market.get("bettingType") != "OVER_UNDER" or str(market.get("bookmakerId")) not in bookmaker_ids:
            continue
        if market.get("bettingScope") not in ("FULL_TIME_OVER_TIME", "FULL_TIME"):
            continue
        over = under = None
        line = num(market.get("handicap") or market.get("line"))
        for outcome in market.get("odds") or []:
            label = str(outcome.get("type") or outcome.get("selection") or outcome.get("name") or "").lower()
            side = str(outcome.get("side") or "").lower()
            value = num(outcome.get("value"))
            if "over" in label or side == "over": over = value
            elif "under" in label or side == "under": under = value
            if line is None: line = num(outcome.get("handicap") or outcome.get("line"))
        if line is not None and (over is not None or under is not None):
            totals.append({"line":line,"over":over,"under":under,"scope":market.get("bettingScope")})
    if totals:
        # Prefer the line with both prices closest to balanced; otherwise first complete line.
        complete = [x for x in totals if x["over"] and x["under"]]
        if complete:
            selected = min(complete, key=lambda x: abs(x["over"] - x["under"]))
        else:
            selected = totals[0]
    else:
        selected = {}
    if all(x is None for x in (home_odd, away_odd, selected.get("line"), selected.get("over"), selected.get("under"))):
        return None
    return {
        "bookmaker":"Bet365", "moneylineHome":home_odd, "moneylineAway":away_odd,
        "totalLine":selected.get("line"), "overOdds":selected.get("over"),
        "underOdds":selected.get("under"), "totalMarkets":totals,
        "oddsScope":selected.get("scope"), "quoteStatus":"OK"
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--from", dest="start"); p.add_argument("--to", dest="end")
    p.add_argument("--no-odds", action="store_true")
    a = p.parse_args()
    today = dt.datetime.now(ROME).date()
    start = dt.date.fromisoformat(a.start) if a.start else today - dt.timedelta(days=7)
    end = dt.date.fromisoformat(a.end) if a.end else today + dt.timedelta(days=7)
    archive = {"schema":3,"games":[]}
    if OUT.exists():
        archive = json.loads(OUT.read_text(encoding="utf-8"))
    games = {str(g["id"]):g for g in archive.get("games",[]) if g.get("id")}
    pages_events = {}
    for url in PAGES:
        html = get(url)
        print(f"Diretta {url}: HTTP OK, {len(html)} byte")
        for feed_name in ("summary-fixtures","summary-results"):
            parsed = parse_feed(get_feed(html, feed_name))
            print(f"{feed_name}: {len(parsed)} eventi")
            for ev in parsed:
                g = make_game(ev)
                if g and start <= dt.date.fromisoformat(g["date"]) <= end:
                    pages_events[g["id"]] = g
    if not pages_events:
        raise SystemExit(f"Nessun evento NBA trovato tra {start} e {end}; archivio lasciato intatto.")

    updated_quotes = 0
    quote_errors = 0
    now = dt.datetime.now(dt.timezone.utc)
    for event_id, fresh in pages_events.items():
        old = games.get(event_id, {})
        merged = {**old, **fresh}
        merged.setdefault("quoteHistory", [])
        # Fetch live Bet365 markets only for not-yet-started games.
        start_utc = dt.datetime.fromisoformat(fresh["startTimeUtc"])
        if not a.no_odds and start_utc > now:
            try:
                q = odds_request(event_id)
                if q:
                    stamp = now.isoformat()
                    snapshot = {"capturedAt":stamp, **q}
                    hist = merged.setdefault("quoteHistory", [])
                    signature = json.dumps({k:q.get(k) for k in ("moneylineHome","moneylineAway","totalLine","overOdds","underOdds")}, sort_keys=True)
                    previous_signature = None
                    if hist:
                        previous_signature = json.dumps({k:hist[-1].get(k) for k in ("moneylineHome","moneylineAway","totalLine","overOdds","underOdds")}, sort_keys=True)
                    if signature != previous_signature:
                        hist.append(snapshot)
                        merged["quoteHistory"] = hist[-200:]
                    merged.update({k:v for k,v in q.items() if k != "totalMarkets"})
                    merged["totalMarkets"] = q.get("totalMarkets", [])
                    merged["quoteCapturedAt"] = stamp
                    merged["quoteType"] = "CURRENT"
                    merged["quoteSource"] = "Diretta.it"
                    updated_quotes += 1
                else:
                    merged.setdefault("quoteStatus", "BET365_NON_DISPONIBILE")
            except Exception as exc:
                quote_errors += 1
                merged["quoteStatus"] = "ERRORE_RECUPERO"
                print(f"Quote {event_id}: {exc}")
        elif start_utc <= now and merged.get("quoteHistory"):
            # Closing line is the last quote captured before tip-off, not a retroactive reconstruction.
            last = merged["quoteHistory"][-1]
            merged["closingLine"] = {k:last.get(k) for k in
                ("moneylineHome","moneylineAway","totalLine","overOdds","underOdds","capturedAt")}
            merged["quoteType"] = "CLOSING_LINE_SALVATA"
        elif start_utc <= now:
            merged["quoteType"] = "CHIUSA_SENZA_SNAPSHOT_PREMATCH"
        games[event_id] = merged

    # Archive all known games; preserve all unknown legacy fields and existing history.
    payload = {
        "schema":3,"source":"Diretta.it","bookmaker":"Bet365",
        "updatedAt":now.isoformat(),"period":{"from":start.isoformat(),"to":end.isoformat()},
        "games":sorted(games.values(),key=lambda g:(g.get("date",""),g.get("startTimeUtc",""))),
        "lastRun":{"gamesInWindow":len(pages_events),"bet365QuotesUpdated":updated_quotes,
                   "quoteErrors":quote_errors,"eventsParsed":len(pages_events)}
    }
    OUT.parent.mkdir(parents=True,exist_ok=True)
    tmp=OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(OUT)
    print(f"ARCHIVIO: {len(pages_events)} eventi aggiornati; quote Bet365 aggiornate: {updated_quotes}; errori quote: {quote_errors}")
    if quote_errors: raise SystemExit("Raccolta completata parzialmente: controllare gli errori quote nei log.")

if __name__=="__main__": main()
