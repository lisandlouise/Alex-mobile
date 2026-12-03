#!/usr/bin/env python3
"""Seconda verifica fonti giocatori/infortuni: CDN NBA con intestazioni da browser, API pubbliche ESPN, feed Diretta (formazioni, assenti, statistiche).
Solo letture di prova. Scrive data/verifica_fonti/verifica_nba2.md. Esce sempre con 0."""
import datetime, glob, json, pathlib, re, time, traceback, urllib.error, urllib.request

OUT = pathlib.Path("data/verifica_fonti/verifica_nba2.md")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
R = []


def log(m=""):
    print(m, flush=True); R.append(m)


def get(url, headers=None, timeout=20, maxb=3_000_000):
    h = {"User-Agent": UA, "Accept": "application/json, text/plain, */*", "Accept-Language": "it-IT,it;q=0.9,en;q=0.8"}
    h.update(headers or {})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
            return r.status, r.read(maxb)
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read(3000)
        except Exception:
            return e.code, b""
    except Exception as e:
        return "errore: %s" % str(e)[:80], b""


def snip(b, n=240):
    if isinstance(b, bytes):
        b = b.decode("utf-8", "replace")
    return re.sub(r"\s+", " ", b[:n])


def js(b):
    try:
        return json.loads(b.decode("utf-8"))
    except Exception:
        return None


def main():
    log("# Verifica 2: giocatori e infortuni - %s UTC" % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"))
    log("")
    log("## A. CDN NBA con intestazioni da browser")
    nbah = {"Referer": "https://www.nba.com/", "Origin": "https://www.nba.com"}
    st, b = get("https://cdn.nba.com/static/json/liveData/scoreboard/todaysScoreboard_00.json", nbah)
    log("- calendario del giorno: %s, %d B%s" % (st, len(b), "" if st == 200 else ", estratto: " + snip(b, 150)))
    log("")
    log("## B. ESPN (API pubbliche non ufficiali)")
    base = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/"
    ev = None
    for label, u in [("calendario oggi", base + "scoreboard"), ("calendario 2026-12-01", base + "scoreboard?dates=20261201")]:
        st, b = get(u)
        d = js(b) if st == 200 else None
        n = len((d or {}).get("events", []))
        log("- %s: %s, %d B, partite %d" % (label, st, len(b), n))
        if d and d.get("events") and label.endswith("12-01"):
            ev = d["events"][0]
            c = ev["competitions"][0]
            log("  esempio: %s (id %s), stato %s" % (ev.get("shortName"), ev.get("id"), ev["status"]["type"]["description"]))
    if ev:
        st, b = get(base + "summary?event=%s" % ev["id"])
        d = js(b) if st == 200 else None
        log("- box score summary?event=%s: %s, %d B" % (ev["id"], st, len(b)))
        if d:
            log("  sezioni: %s" % ", ".join(sorted(d.keys())))
            try:
                t = d["boxscore"]["players"][0]
                log("  giocatori squadra 1: %d; colonne: %s" % (len(t["statistics"][0]["athletes"]), ", ".join(t["statistics"][0].get("labels", []))))
                a = t["statistics"][0]["athletes"][0]
                log("  esempio: %s %s" % (a["athlete"].get("displayName"), a.get("stats")))
            except Exception as e:
                log("  lettura box score non riuscita: %s" % e)
            if d.get("injuries"):
                log("  infortuni nel summary: %s" % snip(json.dumps(d["injuries"]), 300))
    st, b = get(base + "injuries")
    d = js(b) if st == 200 else None
    log("- injuries: %s, %d B" % (st, len(b)))
    if d:
        log("  chiavi: %s" % ", ".join(d.keys()))
        try:
            tm = d["injuries"][0]
            log("  squadra 1: %s, %d infortunati" % (tm.get("displayName"), len(tm["injuries"])))
            log("  esempio: %s" % snip(json.dumps(tm["injuries"][0]), 500))
        except Exception as e:
            log("  lettura non riuscita: %s (%s)" % (e, snip(b, 200)))
    log("")
    log("## C. Feed Diretta (stesso accesso del collector)")
    gid = None
    try:
        files = sorted(glob.glob("data/diretta_nba/2026-27.json"))
        games = [g for g in json.loads(pathlib.Path(files[0]).read_text(encoding="utf-8"))["games"].values() if g.get("oc")]
        games.sort(key=lambda g: g.get("ts") or 0)
        gid = games[-1]["id"]
        log("- partita di prova: %s (%s-%s)" % (gid, games[-1].get("hn"), games[-1].get("an")))
    except Exception as e:
        log("- partita di prova non trovata: %s" % e)
    if gid:
        hh = {"x-fsign": "SW9D1eZo", "Referer": "https://www.diretta.it/", "Origin": "https://www.diretta.it"}
        for pre in ("df_lu_1_", "df_st_1_", "df_su_1_", "df_sui_1_", "df_ps_1_", "df_pl_1_", "df_mh_1_", "df_hh_1_"):
            st, b = get("https://www.diretta.it/x/feed/%s%s" % (pre, gid), hh, maxb=600000)
            txt = b.decode("utf-8", "replace")
            key = [k for k in ("assent", "infortun", "injur", "squalific", "titolari", "formazion", "minut", "punti", "rimbalz") if k in txt.lower()]
            log("- %s: %s, %d B, parole chiave: %s" % (pre, st, len(b), ",".join(key) or "nessuna"))
            if st == 200 and b:
                log("  estratto: %s" % snip(b, 300))
            time.sleep(0.5)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(R) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("\n".join(R) + "\nERRORE:\n" + traceback.format_exc(), encoding="utf-8")
