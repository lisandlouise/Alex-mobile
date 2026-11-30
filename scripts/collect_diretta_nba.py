#!/usr/bin/env python3
"""ALEX NBA collector: Diretta.it only; Bet365 only; never invent odds."""
from __future__ import annotations
import argparse, datetime as dt, json, re, time
from pathlib import Path
from urllib.parse import urljoin
import requests

BASE = "https://www.diretta.it"
PAGES = [BASE + "/basket/usa/nba/calendario/", BASE + "/basket/usa/nba/risultati/"]
OUT = Path("data/diretta_nba.json")
S = requests.Session()
S.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
    "Accept-Language": "it-IT,it;q=0.9,en;q=0.8",
    "Referer": BASE + "/",
})


def get(url):
    error = None
    for attempt in range(3):
        try:
            response = S.get(url, timeout=35)
            response.raise_for_status()
            return response.text
        except Exception as exc:
            error = exc
            time.sleep(attempt + 1)
    raise RuntimeError(f"Download fallito {url}: {error}")


def normalize(text):
    for old, new in ((r"\u00ac", "¬"), (r"\u00f7", "÷"), (r"\u007e", "~"),
                     (r"\u00AC", "¬"), (r"\u00F7", "÷"), (r"\u007E", "~")):
        text = text.replace(old, new)
    return text


def feed(html, name):
    """Supporta più disposizioni del bootstrap e verifica il marcatore evento."""
    escaped = re.escape(name)
    patterns = [
        r"initialFeeds\s*\[\s*['\"]" + escaped + r"['\"]\s*\]\s*=\s*\{[\s\S]{0,8000}?\bdata\s*:\s*`([\s\S]*?)`",
        r"['\"]" + escaped + r"['\"]\s*:\s*\{[\s\S]{0,8000}?\bdata\s*:\s*`([\s\S]*?)`",
    ]
    for pattern in patterns:
        match = re.search(pattern, html)
        if match and "AA" in match.group(1):
            return normalize(match.group(1))

    for key in re.finditer(escaped, html):
        tail = html[key.end():key.end() + 50000]
        for pattern in (r'"data"\s*:\s*"((?:\\.|[^"\\])*)"',
                        r"'data'\s*:\s*'((?:\\.|[^'\\])*)'"):
            match = re.search(pattern, tail)
            if match:
                raw = match.group(1)
                try:
                    raw = json.loads('"' + raw + '"')
                except Exception:
                    pass
                raw = normalize(raw)
                if "AA÷" in raw or "~AA÷" in raw:
                    return raw

    # Last fallback: recover the encoded event string from the page source.
    marker = re.search(r"~AA(?:\\u00f7|÷)", html)
    if marker:
        raw = normalize(html[max(0, marker.start()-30000):marker.start()+1500000])
        if "AA÷" in raw:
            return raw
    return ""


def split_events(blob):
    result = []
    for chunk in re.split(r"(?=~AA÷)", normalize(blob or "")):
        if not chunk.startswith("~AA÷"):
            continue
        event = {}
        for token in chunk.strip("¬").split("¬"):
            if "÷" in token:
                key, value = token.split("÷", 1)
                event.setdefault(key, value)
        if event.get("AA"):
            result.append(event)
    return result


def integer(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def to_game(event):
    epoch = integer(event.get("AD"))
    home, away = (event.get("AE") or "").strip(), (event.get("AF") or "").strip()
    if not epoch or not home or not away:
        return None
    start = dt.datetime.fromtimestamp(epoch, dt.timezone.utc)
    hs, aws = integer(event.get("AG")), integer(event.get("AH"))
    final = hs is not None and aws is not None and event.get("AB") not in ("0", "1")
    return {
        "id": str(event["AA"]), "date": start.date().isoformat(),
        "startTimeUtc": start.isoformat(), "home": home, "away": away,
        "homeScore": hs if final else None, "awayScore": aws if final else None,
        "score": f"{hs}-{aws}" if final else "",
        "statusCode": event.get("AB"),
        "statusText": "Conclusa" if final else "Da giocare/in corso",
        "source": "Diretta.it", "sourceUrl": PAGES[0],
        "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
    }


def extract_links(html):
    found = set()
    for href in re.findall("href=[\\\"']([^\\\"']+)[\\\"']", html, re.I):
        url = urljoin(PAGES[0], href)
        if "diretta.it" in url and ("/match/" in url or "/partita/" in url):
            found.add(url)
    return sorted(found)


def bet365_quotes(html):
    # Conservative placeholder parser: only explicit structured Bet365 JSON is accepted.
    result = {"bookmaker": "Bet365", "moneylineHome": None, "moneylineAway": None,
              "totalLine": None, "overOdds": None, "underOdds": None,
              "quoteStatus": "NON_TROVATE"}
    for script in re.findall(r"<script[^>]*>(.*?)</script>", html, re.S | re.I):
        if "bet365" not in script.lower():
            continue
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
                        for outcome in outcomes if isinstance(outcomes, list) else []:
                            if not isinstance(outcome, dict):
                                continue
                            name = " ".join(str(outcome.get(k, "")) for k in ("name", "label", "outcome")).lower()
                            odd = outcome.get("odds") or outcome.get("price") or outcome.get("decimalOdds")
                            try:
                                odd = float(str(odd).replace(",", "."))
                            except (TypeError, ValueError):
                                odd = None
                            side = str(outcome.get("side") or outcome.get("position") or "").lower()
                            if any(x in label for x in ("money", "1x2", "winner")):
                                if side in ("home", "1"):
                                    result["moneylineHome"] = odd
                                elif side in ("away", "2"):
                                    result["moneylineAway"] = odd
                            if any(x in label for x in ("total", "over/under", "totals")):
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
    keys = ("moneylineHome", "moneylineAway", "totalLine", "overOdds", "underOdds")
    if any(result[k] is not None for k in keys):
        result["quoteStatus"] = "OK" if all(result[k] is not None for k in keys) else "PARZIALI"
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

    archive = {"schema": 1, "games": []}
    if OUT.exists():
        try:
            archive = json.loads(OUT.read_text(encoding="utf-8"))
        except Exception as exc:
            raise SystemExit(f"Archivio esistente illeggibile: {exc}")
    games = {str(g["id"]): g for g in archive.get("games", []) if g.get("id")}

    pages = []
    for url in PAGES:
        html = get(url)
        pages.append((url, html))
        print(f"PAGINA {url}: {len(html)} byte")

    found_ids = set()
    for url, html in pages:
        for name in ("summary-fixtures", "summary-results"):
            raw = feed(html, name)
            events = split_events(raw)
            print(f"{name}: {len(events)} eventi incorporati in {url}")
            for event in events:
                game = to_game(event)
                if not game:
                    continue
                day = dt.date.fromisoformat(game["date"])
                if start <= day <= end:
                    previous = games.get(game["id"], {})
                    games[game["id"]] = {**previous, **game,
                                         "quoteHistory": previous.get("quoteHistory", [])}
                    found_ids.add(game["id"])

    if not found_ids:
        raise SystemExit("ERRORE: nessuna partita nella finestra richiesta. Archivio precedente non modificato.")

    if not args.skip_odds:
        links = []
        for _, html in pages:
            links.extend(extract_links(html))
        for url in dict.fromkeys(links):
            try:
                page = get(url)
                for event_id, game in games.items():
                    if event_id in url or event_id in page:
                        quotes = bet365_quotes(page)
                        if quotes["quoteStatus"] != "NON_TROVATE":
                            captured = dt.datetime.now(dt.timezone.utc).isoformat()
                            history = game.setdefault("quoteHistory", [])
                            if not history or history[-1].get("capturedAt", "")[:16] != captured[:16]:
                                history.append({"capturedAt": captured, **quotes})
                            for key, value in quotes.items():
                                if key != "bookmaker":
                                    game[key] = value
                            game["bookmaker"] = "Bet365"
                            game["quoteType"] = "CLOSING_LINE" if dt.date.fromisoformat(game["date"]) < today else "CURRENT"
                time.sleep(0.15)
            except Exception as exc:
                print(f"Scheda non letta {url}: {exc}")

    selected = [g for g in games.values() if start <= dt.date.fromisoformat(g["date"]) <= end]
    selected.sort(key=lambda g: (g["date"], g["startTimeUtc"], g["home"]))
    payload = {
        "schema": 2, "source": "Diretta.it", "bookmaker": "Bet365",
        "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "period": {"from": start.isoformat(), "to": end.isoformat()},
        "games": sorted(games.values(), key=lambda g: (g["date"], g["startTimeUtc"])),
        "lastRun": {
            "gamesInWindow": len(selected), "eventsParsed": len(found_ids),
            "bet365QuotesFound": sum(1 for g in selected if any(g.get(k) is not None for k in
                ("moneylineHome", "moneylineAway", "totalLine", "overOdds", "underOdds"))),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    temp = OUT.with_suffix(".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(OUT)
    print(f"SALVATO {OUT}: {len(selected)} partite nella finestra; quote Bet365 associate a {payload['lastRun']['bet365QuotesFound']} partite.")
    print("Quote non riconosciute restano vuote: nessun dato inventato.")


if __name__ == "__main__":
    main()
