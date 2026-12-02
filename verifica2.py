#!/usr/bin/env python3
"""Verifica fonti 2 (OddsPapi): profondita' storico, limiti, righe prima/dopo l'inizio, codici mercato.

Richiede verifica_fonti.py nella stessa cartella (funzioni condivise) e ODDSPAPI_KEY.
Scrive data/verifica_fonti/verifica2.md (sotto 50 KB). Esce sempre con 0.
"""
import datetime
import json
import os
import re
import time
import traceback

os.environ.setdefault("MAX_CALLS", "20")
import verifica_fonti as v

v.raw_get.__defaults__ = (None, 300, 400_000_000)   # risposte storiche molto grandi
NBA_TOURNAMENT = 132
TARGETS = (3, 7, 14, 30)
SLUGS_A = ["pinnacle", "bet365.it", "sisal.it"]
SLUGS_B = ["goldbet.it", "eurobet.it"]
R = []
HEADERS = {}


def log(m=""):
    print(m, flush=True)
    R.append(str(m))


def iso(s):
    try:
        return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def op2(path, **params):
    """Come v.op ma restituisce anche le intestazioni di risposta."""
    if v.CALLS[0] >= v.MAX_CALLS:
        return None, None, "tetto richieste", {}
    wait = 5.5 - (time.time() - v.LAST[0])
    if wait > 0:
        time.sleep(wait)
    params["apiKey"] = v.KEY
    v.CALLS[0] += 1
    url = "%s%s?%s" % (v.OP, path, v.urllib.parse.urlencode(params))
    st, text, hdr = v.raw_get(url)
    v.LAST[0] = time.time()
    if st == 429:
        m = re.search(r"retryMs\D+(\d+)", text or "")
        time.sleep(min(30, (int(m.group(1)) / 1000.0 if m else 6)))
        v.CALLS[0] += 1
        st, text, hdr = v.raw_get(url)
        v.LAST[0] = time.time()
    if not HEADERS:
        HEADERS.update(hdr)
    try:
        return st, json.loads(text), text, hdr
    except Exception:
        return st, None, text, hdr


def rows_of(obj):
    """(slug, market, outcome, player) -> righe ordinate, da qualsiasi struttura annidata."""
    out = {}

    def walk(node, path):
        if isinstance(node, list):
            if node and isinstance(node[0], dict) and "price" in node[0] and len(path) >= 4:
                out[tuple(path[-4:])] = sorted(node, key=lambda r: str(r.get("createdAt")))
            return
        if isinstance(node, dict):
            for k, val in node.items():
                walk(val, path + [str(k)])
    walk(obj, [])
    return out


def main():
    log("# Verifica fonti 2 - %s UTC" % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"))
    if not v.KEY:
        log("ODDSPAPI_KEY non impostata")
        return
    now = time.time()
    # --- codici mercato
    st, obj, text, hdr = op2("/markets", sportId=11)
    defs = v.items(obj)
    log("## 4. Codici mercato (/markets, sportId 11): HTTP %s, %d definizioni" % (st, len(defs)))
    names = {}
    fam = {}
    for m in defs:
        if isinstance(m, dict) and m.get("sportId") in (11, None):
            names[str(m.get("marketId"))] = m
    by_name = {}
    for k, m in names.items():
        by_name.setdefault(m.get("marketName"), []).append(k)
    for nm, ids in sorted(by_name.items(), key=lambda kv: -len(kv[1]))[:14]:
        ex = names[ids[0]]
        log("- %-38s %4d id (es. %s: periodo %s, tipo %s, linea %s, esiti %s)" % (
            str(nm)[:38], len(ids), ids[0], ex.get("period"), ex.get("marketType"), ex.get("handicap"), ex.get("marketLength")))
    for k in ("111", "112", "113", "11344", "111460"):
        m = names.get(k)
        log("  codice %s = %s" % (k, ("%s | periodo %s | tipo %s | linea %s | esiti %s %s" % (
            m.get("marketName"), m.get("period"), m.get("marketType"), m.get("handicap"), m.get("marketLength"),
            [(o.get("outcomeId"), o.get("outcomeName")) for o in (m.get("outcomes") or [])][:3])) if m else "non trovato"))

    def family(mid):
        m = names.get(str(mid)) or {}
        nm, per = str(m.get("marketName") or ""), str(m.get("period") or "")
        if nm.startswith("Winner (incl") and per == "result":
            return "ML"
        if nm == "Over Under (incl. overtime)":
            return "OU"
        if nm == "Handicap (incl. overtime)":
            return "AH"
        return None

    # --- partite NBA degli ultimi 30 giorni
    end = datetime.date.today() - datetime.timedelta(days=1)
    start = end - datetime.timedelta(days=32)
    st, obj, text, hdr = op2("/fixtures", sportId=11, tournamentId=NBA_TOURNAMENT, **{"from": start.isoformat(), "to": end.isoformat()})
    fx = v.items(obj)
    log("## Partite NBA %s..%s: HTTP %s, %d" % (start, end, st, len(fx)))
    if not fx:
        log("- " + v.short(text, 250))
    fixtures = sorted([f for f in fx if v.fix_start(f)], key=lambda f: v.fix_start(f))

    # --- 1) profondita' storico
    log("## 1. Profondita' dello storico (/historical-odds, bookmaker pinnacle)")
    for n in TARGETS:
        if not fixtures:
            break
        f = min(fixtures, key=lambda f: abs(v.fix_start(f) - (now - n * 86400)))
        age = (now - v.fix_start(f)) / 86400
        st, obj, text, hdr = op2("/historical-odds", fixtureId=f.get("fixtureId") or f.get("id"), bookmakers="pinnacle", active="true")
        rr = rows_of(obj) if obj else {}
        first = min((r[0].get("createdAt") for r in rr.values()), default=None)
        log("- %2d giorni fa (%.1f giorni, %s - %s): HTTP %s, %d serie, %d righe, primo orario %s%s" % (
            n, age, f.get("participant1Name"), f.get("participant2Name"), st, len(rr),
            sum(len(r) for r in rr.values()), first, "" if st == 200 else " | " + v.short(text, 120)))

    # --- 2) limiti
    log("## 2. Limite richieste")
    keep = {k: val for k, val in HEADERS.items() if re.search(r"limit|remain|quota|rate|retry|cooldown", k, re.I)}
    log("- intestazioni di risposta utili: %s" % (json.dumps(keep) if keep else "nessuna (la quota restante non e' nelle intestazioni)"))
    log("- il tetto di 45 era un limite del mio script (MAX_CALLS), non di OddsPapi")
    log("- documentazione: piano gratuito 250 richieste AL MESE (blog OddsPapi); cooldown 5 s su /historical-odds, 1 s su /markets")

    # --- 3) prima/durante la partita
    log("## 3. Prima e dopo l'inizio (partita piu' recente conclusa)")
    done = [f for f in fixtures if v.fix_start(f) < now - 5 * 3600]
    if not done:
        log("- nessuna partita conclusa trovata")
        return
    f = done[-1]
    fid = f.get("fixtureId") or f.get("id")
    t0 = v.fix_start(f)
    log("- %s - %s, inizio %s UTC, id %s" % (f.get("participant1Name"), f.get("participant2Name"),
                                            datetime.datetime.fromtimestamp(t0, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"), fid))
    st, obj, text, hdr = op2("/bookmakers")
    bm = v.items(obj)
    ex = [str(b.get("slug") or b.get("_key") or "") for b in bm if "betfair" in json.dumps(b).lower()]
    log("- slug Betfair nel catalogo: %s" % (", ".join(ex) or "nessuno"))
    exch = [s for s in ex if "ex" in s.lower()][:1]
    groups = [SLUGS_A, SLUGS_B + exch]
    agg = {}
    for g in groups:
        st, obj, text, hdr = op2("/historical-odds", fixtureId=fid, bookmakers=",".join(g), active="true")
        log("- chiamata [%s]: HTTP %s%s" % (",".join(g), st, "" if st == 200 else " | " + v.short(text, 150)))
        if st != 200 or obj is None:
            continue
        for (slug, mid, oc, pl), rows in rows_of(obj).items():
            fm = family(mid)
            if not fm:
                continue
            a = agg.setdefault((slug, fm), {"mid": set(), "pre": [], "post": []})
            a["mid"].add(mid)
            for r in rows:
                t = iso(r.get("createdAt"))
                if t is None:
                    continue
                (a["pre"] if t <= t0 else a["post"]).append(t)
    log("slug | mercato | n.linee | PRIMA: righe, primo, ultimo (ore dall'inizio) | DOPO: righe, primo, ultimo")
    fmt = lambda t: "%.1f" % ((t - t0) / 3600.0)
    for (slug, fm), a in sorted(agg.items()):
        pre, post = sorted(a["pre"]), sorted(a["post"])
        log("%s | %s | %d | %d, %s, %s | %d, %s, %s" % (
            slug, fm, len(a["mid"]), len(pre), fmt(pre[0]) if pre else "-", fmt(pre[-1]) if pre else "-",
            len(post), fmt(post[0]) if post else "-", fmt(post[-1]) if post else "-"))
    seen = {(s, fm) for (s, fm) in agg}
    for s in SLUGS_A + SLUGS_B + exch:
        for fm in ("ML", "OU", "AH"):
            if (s, fm) not in seen:
                log("%s | %s | assente" % (s, fm))
    log("- limite: campo 'limit' delle righe = limite di puntata pubblicato dal bookmaker, se lo pubblica (FAQ OddsPapi)")
    log("Richieste usate: %d" % v.CALLS[0])


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("ERRORE:\n" + traceback.format_exc())
    p = v.OUT / "verifica2.md"
    p.write_text("\n".join(R)[:48000], encoding="utf-8")
