#!/usr/bin/env python3
"""Verifica raggiungibilita' dai server GitHub: dati ufficiali NBA (calendario, box score, infortuni) e home dei book.
Registra solo codice, dimensione e un breve estratto. NON preleva quote. Scrive data/verifica_fonti/verifica_nba.md. Esce sempre con 0."""
import datetime, json, pathlib, re, time, traceback, urllib.error, urllib.request

OUT = pathlib.Path("data/verifica_fonti/verifica_nba.md")
UA = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/126.0 Mobile Safari/537.36"
R = []


def log(m=""):
    print(m, flush=True); R.append(m)


def get(url, headers=None, timeout=20, maxb=200000):
    h = {"User-Agent": UA, "Accept": "*/*"}
    h.update(headers or {})
    t = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
            b = r.read(maxb)
            return r.status, b, dict(r.headers), time.time() - t
    except urllib.error.HTTPError as e:
        try:
            b = e.read(5000)
        except Exception:
            b = b""
        return e.code, b, dict(e.headers or {}), time.time() - t
    except Exception as e:
        return "errore: %s" % str(e)[:100], b"", {}, time.time() - t


def snip(b, n=200):
    return re.sub(r"\s+", " ", b[:n].decode("utf-8", "replace"))


def main():
    log("# Verifica fonti NBA e raggiungibilita' book - %s UTC" % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"))
    log("")
    log("## 1. Dati ufficiali NBA (cdn.nba.com)")
    st, b, h, dt = get("https://cdn.nba.com/static/json/liveData/scoreboard/todaysScoreboard_00.json")
    log("- calendario del giorno: %s, %d B, %.1fs" % (st, len(b), dt))
    gid = None
    if st == 200:
        try:
            d = json.loads(b.decode("utf-8"))
            gs = d["scoreboard"]["games"]
            log("  data %s, partite %d" % (d["scoreboard"].get("gameDate"), len(gs)))
            for g in gs[:3]:
                log("  - %s %s-%s, stato %s" % (g.get("gameId"), g["homeTeam"]["teamTricode"], g["awayTeam"]["teamTricode"], g.get("gameStatusText")))
            fin = [g for g in gs if g.get("gameStatus") in (2, 3)]
            gid = (fin or gs or [{}])[0].get("gameId")
        except Exception as e:
            log("  lettura non riuscita: %s" % e)
    if gid:
        st, b, h, dt = get("https://cdn.nba.com/static/json/liveData/boxscore/boxscore_%s.json" % gid, maxb=3_000_000)
        log("- box score %s: %s, %d B, %.1fs" % (gid, st, len(b), dt))
        if st == 200:
            try:
                g = json.loads(b.decode("utf-8"))["game"]
                p = g["homeTeam"]["players"][0]
                log("  campi giocatore: %s" % ", ".join(sorted(p.keys())))
                log("  campi statistiche: %s" % ", ".join(sorted(p.get("statistics", {}).keys())[:40]))
            except Exception as e:
                log("  lettura non riuscita: %s" % e)
    st, b, h, dt = get("https://cdn.nba.com/static/json/staticData/scheduleLeagueV2.json", maxb=300)
    log("- calendario stagione: %s, %.1fs" % (st, dt))
    log("")
    log("## 2. Rapporto infortuni ufficiale (PDF, oggi e ieri UTC)")
    today = datetime.datetime.now(datetime.timezone.utc).date()
    found = 0
    for day in (today, today - datetime.timedelta(days=1)):
        for hh in ("01PM", "02PM", "03PM", "04PM", "05PM", "06PM", "07PM", "08PM", "09PM", "10PM", "11PM", "12PM", "11AM"):
            u = "https://ak-static.cms.nba.com/referee/injury/Injury-Report_%s_%s.pdf" % (day.isoformat(), hh)
            st, b, h, dt = get(u, maxb=300)
            if st == 200:
                found += 1
                log("- TROVATO %s_%s: %s, last-modified %s" % (day.isoformat(), hh, st, h.get("Last-Modified")))
            time.sleep(0.2)
    log("- PDF trovati: %d (se 0, il formato del nome o l'accesso non vanno)" % found)
    log("")
    log("## 3. stats.nba.com (spesso blocca i server cloud)")
    st, b, h, dt = get("https://stats.nba.com/stats/leaguegamelog?Counter=0&Direction=DESC&LeagueID=00&PlayerOrTeam=P&Season=2026-27&SeasonType=Regular+Season&Sorter=DATE",
                       headers={"Referer": "https://www.nba.com/", "Origin": "https://www.nba.com", "x-nba-stats-origin": "stats", "x-nba-stats-token": "true"}, timeout=25, maxb=2000)
    log("- leaguegamelog giocatori: %s, %.1fs, estratto: %s" % (st, dt, snip(b, 120)))
    log("")
    log("## 4. Home dei book (solo codice di risposta, nessun prelievo di quote)")
    for name, u in [("Goldbet", "https://www.goldbet.it/"), ("Sisal", "https://www.sisal.it/"), ("bet365.it", "https://www.bet365.it/"),
                    ("Eurobet", "https://www.eurobet.it/"), ("Snai", "https://www.snai.it/")]:
        st, b, h, dt = get(u, maxb=20000)
        low = b.decode("utf-8", "replace").lower()
        flags = [k for k in ("cloudflare", "captcha", "access denied", "akamai", "incapsula", "just a moment") if k in low]
        log("- %s: %s, %.1fs, server=%s, segnali anti-bot: %s" % (name, st, dt, h.get("Server") or h.get("server"), ",".join(flags) or "nessuno"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(R) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("\n".join(R) + "\nERRORE:\n" + traceback.format_exc(), encoding="utf-8")
