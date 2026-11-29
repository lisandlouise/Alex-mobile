#!/usr/bin/env python3
# ALEX NBA collector — Diretta.it only; Bet365 only; no fabricated odds.
from __future__ import annotations
import argparse
import datetime as dt
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin
import requests

BASE = "https://www.diretta.it"
CALENDAR = BASE + "/basket/usa/nba/calendario/"
RESULTS = BASE + "/basket/usa/nba/risultati/"
OUT = Path("data/diretta_nba.json")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "it-IT,it;q=0.9,en;q=0.8",
    "Referer": BASE + "/",
}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)


def get(url):
    error = None
    for attempt in range(3):
        try:
            response = SESSION.get(url, timeout=35)
            response.raise_for_status()
            return response.text
        except Exception as exc:
            error = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Impossibile scaricare {url}: {error}")


def normalize_feed(value):
    for old, new in (
        (r"\u00ac", "¬"), (r"\u00f7", "÷"), (r"\u007e", "~"),
        (r"\u00AC", "¬"), (r"\u00F7", "÷"), (r"\u007E", "~"),
    ):
        value = value.replace(old, new)
    return value


def feed(html, name):
    # Gestisce il bootstrap classico e le varianti con stringhe JSON.
    patterns = [
        "initialFeeds\\s*\\[\\s*[\\"']" + re.escape(name) + "[\\"']\\s*\\]\\s*=\\s*\\{[\\s\\S]{0,3000}?\\bdata\\s*:\\s*`([\\s\\S]*?)`",
        "[\\"']" + re.escape(name) + "[\\"']\\s*:\\s*\\{[\\s\\S]{0,3000}?\\bdata\\s*:\\s*`([\\s\\S]*?)`",
    ]
    for pattern in patterns:
        match = re.search(pattern, html)
        if match and match.group(1):
            return normalize_feed(match.group(1))

    for key_match in re.finditer(re.escape(name), html):
        tail = html[key_match.end():key_match.end() + 50000]
        patterns = [
            r'\\bdata\\s*:\\s*`([\\s\\S]*?)`',
            r'"data"\\s*:\\s*"((?:\\\\.|[^"\\\\])*)"',
            r"'data'\\s*:\\s*'((?:\\\\.|[^'\\\\])*)'",
        ]
        for pattern in patterns:
            match = re.search(pattern, tail)
            if not match:
                continue
            raw = match.group(1)
            if not raw:
                continue
            if pattern.startswith('"data"'):
                try:
                    raw = json.loads('"' + raw + '"')
                except Exception:
                    pass
            raw = normalize_feed(raw)
            if "AA÷" in raw or "~AA÷" in raw:
                return raw

    # Fallback: the marker may be present even if the feed wrapper changed.
    marker = re.search(r"~AA(?:\\u00f7|÷)", html)
    if marker:
        sample = html[max(0, marker.start() - 20000):marker.start() + 1000000]
        sample = normalize_feed(sample)
        if "AA÷" in sample:
            return sample
    return ""


def split_events(blob):
    if not blob:
        return []
    blob = normalize_feed(blob)
    events = []
    for chunk in re.split(r"(?=~AA÷)", blob):
        if not chunk.startswith("~AA÷"):
            continue
        event = {}
        for token in chunk.strip("¬").split("¬"):
            if "÷" in token:
                key, value = token.split("÷", 1)
                if key and key not in event:
                    event[key] = value
        if event.get("AA"):
            events.append(event)
    return events


def as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def event_to_game(event):
    epoch = as_int(event.get("AD"))
    if not epoch:
        return None
    try:
        start_utc = dt.datetime.fromtimestamp(epoch, dt.timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None
    home = (event.get("AE") or "").strip()
    away = (event.get("AF") or "").strip()
    if not home or not away:
        return None
    home_score = as_int(event.get("AG"))
    away_score = as_int(event.get("AH"))
    final = home_score is not None and away_score is not None and event.get("AB") not in ("0", "1")
    return {
        "id": str(event["AA"]),
        "date": start_utc.date().isoformat(),
        "startTimeUtc": start_utc.isoformat(),
        "home": home,
        "away": away,
        "homeScore": home_score if final else None,
        "awayScore": away_score if final else None,
        "score": f"{home_score}-{away_score}" if final else "",
        "statusCode": event.get("AB"),
        "statusText": "Conclusa" if final else "Da giocare/in corso",
        "source": "Diretta.it",
        "sourceUrl": BASE + "/basket/usa/nba/",
        "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
    }


def extract_links(html):
    links = {}
    for href in re.findall(r'''href=["']([^"']+)["']''', html, re.I):
        url = urljoin(CALENDAR, href)
        if "diretta.it" in url and ("/match/" in url or "/partita/" in url):
            links[url] = url
    return list(links.values())


def find_bet365_markets(html):
    result = {
        "bookmaker": "Bet365",
        "moneylineHome": None, "moneylineAway": None,
        "totalLine": None, "overOdds": None, "underOdds": None,
        "quoteStatus": "NON_TROVATE",
    }
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.S | re.I)
    candidates = [
        script for script in scripts
        if "bet365" in script.lower()
        and any(word in script.lower() for word in ("odds", "market", "outcome", "price"))
    ]
    for script in candidates:
        try:
            obj = json.loads(script.strip())
        except Exception:
            continue
        stack = [obj]
        while stack:
            item = stack.pop()
            if isinstance(item, dict):
                book = " ".join(str(item.get(k, "")) for k in ("name", "bookmaker", "provider", "title")).lower()
                if "bet365" in book:
                    markets = item.get("markets") or item.get("market") or []
                    if isinstance(markets, dict):
                        markets = [markets]
                    for market in markets if isinstance(markets, list) else []:
                        if not isinstance(market, dict):
                            continue
                        label = " ".join(str(market.get(k, "")) for k in ("name", "title", "marketName", "type")).lower()
                        outcomes = market.get("outcomes") or market.get("selections") or []
                        values = []
                        for outcome in outcomes if isinstance(outcomes, list) else []:
                            if not isinstance(outcome, dict):
                                continue
                            name = " ".join(str(outcome.get(k, "")) for k in ("name", "label", "outcome")).lower()
                            odd = outcome.get("odds") or outcome.get("price") or outcome.get("decimalOdds")
                            try:
                                odd = float(str(odd).replace(",", "."))
                            except (TypeError, ValueError):
                                odd = None
                            values.append((name, odd, outcome))
                        if any(word in label for word in ("money", "1x2", "winner", "testa")):
                            for _, odd, outcome in values:
                                side = str(outcome.get("side") or outcome.get("position") or "").lower()
                                if side in ("home", "1"):
                                    result["moneylineHome"] = odd
                                elif side in ("away", "2"):
                                    result["moneylineAway"] = odd
                        if any(word in label for word in ("total", "over/under", "totals")):
                            for name, odd, outcome in values:
                                if "over" in name:
                                    result["overOdds"] = odd
                                elif "under" in name:
                                    result["underOdds"] = odd
                                line = outcome.get("line") or market.get("line")
                                if line is not None:
                                    try:
                                        result["totalLine"] = float(str(line).replace(",", "."))
                                    except (TypeError, ValueError):
                                        pass
                stack.extend(item.values())
            elif isinstance(item, list):
                stack.extend(item)
    fields = ("moneylineHome", "moneylineAway", "totalLine", "overOdds", "underOdds")
    if any(result[key] is not None for key in fields):
        result["quoteStatus"] = "OK" if all(result[key] is not None for key in fields) else "PARZIALI"
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--from", dest="start")
    parser.add_argument("--to", dest="end")
    parser.add_argument("--skip-odds", action="store_true")
    args = parser.parse_args()
    today = dt.datetime.now(dt.timezone.utc).date()
    start = dt.date.fromisoformat(args.start) if args.start else today - dt.timedelta(days=7)
    end = dt.date.fromisoformat(args.end) if args.end else today

    old = {"schema": 1, "games": []}
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8"))
        except Exception as exc:
            raise SystemExit(f"Archivio esistente illeggibile: {exc}")
    games = {str(g["id"]): g for g in old.get("games", []) if g.get("id")}

    pages = []
    for url in (CALENDAR, RESULTS):
        html = get(url)
        pages.append((url, html))
        print(f"PAGINA {url}: {len(html)} byte")

    found_ids = set()
    for url, html in pages:
        for feed_name in ("summary-fixtures", "summary-results"):
            blob = feed(html, feed_name)
            events = split_events(blob)
            print(f"{feed_name}: {len(events)} eventi incorporati in {url}")
            for event in events:
                game = event_to_game(event)
                if not game:
                    continue
                game_date = dt.date.fromisoformat(game["date"])
                if not (start <= game_date <= end):
                    continue
                event_id = game["id"]
                previous = games.get(event_id, {})
                games[event_id] = {
                    **previous, **game,
                    "quoteHistory": previous.get("quoteHistory", []),
                }
                found_ids.add(event_id)

    if not found_ids:
        raise SystemExit(
            "ERRORE: nessuna partita nella finestra richiesta. "
            "Archivio precedente non modificato."
        )

    if not args.skip_odds:
        links = []
        for _, html in pages:
            links.extend(extract_links(html))
        for url in dict.fromkeys(links):
            try:
                page = get(url)
                for event_id, game in games.items():
                    if event_id in url or event_id in page:
                        quotes = find_bet365_markets(page)
                        if quotes["quoteStatus"] != "NON_TROVATE":
                            captured = dt.datetime.now(dt.timezone.utc).isoformat()
                            snapshot = {"capturedAt": captured, **quotes}
                            history = game.setdefault("quoteHistory", [])
                            if not history or history[-1].get("capturedAt", "")[:16] != captured[:16]:
                                history.append(snapshot)
                            for key, value in quotes.items():
                                if key != "bookmaker":
                                    game[key] = value
                            game["bookmaker"] = "Bet365"
                            game["quoteType"] = (
                                "CLOSING_LINE"
                                if dt.date.fromisoformat(game["date"]) < today
                                else "CURRENT"
                            )
                time.sleep(0.15)
            except Exception as exc:
                print(f"Scheda non letta {url}: {exc}")

    selected = [
        game for game in games.values()
        if start <= dt.date.fromisoformat(game["date"]) <= end
    ]
    selected.sort(key=lambda game: (game["date"], game["startTimeUtc"], game["home"]))
    payload = {
        "schema": 2,
        "source": "Diretta.it",
        "bookmaker": "Bet365",
        "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "period": {"from": start.isoformat(), "to": end.isoformat()},
        "games": sorted(games.values(), key=lambda game: (game["date"], game["startTimeUtc"])),
        "lastRun": {
            "gamesInWindow": len(selected),
            "eventsParsed": len(found_ids),
            "bet365QuotesFound": sum(
                1 for game in selected
                if any(game.get(k) is not None for k in (
                    "moneylineHome", "moneylineAway", "totalLine", "overOdds", "underOdds"
                ))
            ),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUT.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(OUT)
    print(
        f"SALVATO {OUT}: {len(selected)} partite nella finestra; "
        f"quote Bet365 associate a {payload['lastRun']['bet365QuotesFound']} partite."
    )
    print("Quote non presenti nel markup statico restano vuote: nessun dato inventato.")


if __name__ == "__main__":
    main()
