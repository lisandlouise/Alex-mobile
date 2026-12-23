#!/usr/bin/env python3
"""Storico Eurolega da Diretta.it, stesso schema del flat NBA (risultati + apertura/chiusura di tutti i book su testa a testa, totale, handicap).

Richiesta: claude/ritardi-dicembre-dati-fitti.md, punto 2 (21/12/2026). File a parte: data/diretta_eurolega/ (non tocca data/diretta_nba).

Riusa il codice del collector NBA (scripts/collect_diretta_nba.py) cambiando solo torneo, stagioni, cartella e una regola:
qui una partita resta nell'archivio anche se bet365.it non ha quote (nel collector NBA veniva scartata).

Modi:
  scopri   trova su Diretta.it gli identificativi del torneo e delle stagioni (non serve conoscerli prima), li salva in
           data/diretta_eurolega/ids.json e scrive data/diretta_eurolega/scopri.md con tutto quello che ha visto.
           Controlla anche 3 partite per stagione. Da lanciare per primo.
  storico  elenco partite + quote di apertura/chiusura di tutti i book per le stagioni indicate (riprende da dove si e' fermato)
  export   scrive data/diretta_eurolega/flat.csv (una riga per partita) e bookmakers.json

Solo libreria standard. Nessun archivio viene mai svuotato.
"""
import argparse, importlib.util, json, os, pathlib, re, sys, time, traceback

QUI = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("nba", str(QUI / "collect_diretta_nba.py"))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)

DATA = pathlib.Path("data/diretta_eurolega")
PAESE_CANDIDATI = ["6", "8", "200"]          # ordine di prova se la pagina non lo dice (6 = Europa, 8 = Mondo sul sito)
PERCORSI_ARCHIVIO = ["/basket/europa/eurolega/archivio/", "/basket/europa/euroleague/archivio/"]
STAGIONI_DEFAULT = "2015-16,2016-17,2017-18,2018-19,2019-20,2020-21,2021-22,2022-23,2023-24,2024-25,2025-26"
# Numeri delle stagioni su diretta.it, trovati dal modo 'scopri' il 21/12/2026 (torneo YJaj0Opm, paese 6)
IDS_NOTI = {"2014-15": "160", "2015-16": "165", "2016-17": "167", "2017-18": "168", "2018-19": "169", "2019-20": "170",
            "2020-21": "171", "2021-22": "172", "2022-23": "176", "2023-24": "183", "2024-25": "184", "2025-26": "187", "2026-27": "190"}
SOGLIE_FOTO = [24, 6, 1, 0.75, 0.4167, 0.25]       # ore all'inizio a cui si vuole una fotografia (piu' la prima, appena la partita entra nelle 48 ore)


def log(m):
    D.log(m)


def etichetta(anno1, anno2):
    return "%s-%02d" % (anno1, int(anno2) % 100)


def estrai_link_stagioni(html):
    """{etichetta stagione: percorso} dai link della pagina archivio, es. /basket/europa/eurolega-2024-2025/"""
    out = {}
    for m in re.finditer(r'/basket/europa/[a-z0-9-]*?(?:eurolega|euroleague)[a-z0-9-]*?-(\d{4})-(\d{4})/', html or ""):
        out[etichetta(m.group(1), m.group(2))] = m.group(0)
    return out


def indizi_id(html):
    """Tutti i possibili identificativi nel testo della pagina: intestazioni di torneo del feed (ZB, ZC, ZL, ZY) e indirizzi 'tr_'."""
    trs = re.findall(r"tr_3_(\d+)_([A-Za-z0-9]{8})_(\d+)_\d+_\d+_[a-z]{2}_\d+", html or "")
    zb = re.findall(r"ZB÷([^¬~\\]+)", html or "")
    zc = re.findall(r"ZC÷([A-Za-z0-9]{8})", html or "")
    zl = re.findall(r"ZL÷([^¬~\\]+)", html or "")
    return {"tr": sorted(set(trs)), "ZB": sorted(set(zb))[:12], "ZC": sorted(set(zc))[:12], "ZL": sorted(set(zl))[:12]}


def prova_feed(paese, torneo, sid, parte=0):
    url = "%s/x/feed/tr_%s_%s_%s_%s_%d_1_it_1" % (D.BASE, D.SPORT_ID, paese, torneo, sid, parte)
    st, text = D.http_get(url, headers=D.feed_headers(), attempts=2)
    recs = D.parse_feed(text) if st == 200 else []
    return st, recs


def stagione_di(ts):
    d = D.datetime.datetime.fromtimestamp(ts, D.datetime.timezone.utc)
    y = d.year if d.month >= 8 else d.year - 1
    return "%d-%02d" % (y, (y + 1) % 100)


def scopri(args):
    """Il torneo e il paese si leggono dalla pagina (pageinfo 'tournament', intestazione ZB); l'identificativo numerico di ogni
    stagione non e' scritto nella pagina: si prova una scansione dei numeri sul feed e si riconosce la stagione dalle date delle partite."""
    DATA.mkdir(parents=True, exist_ok=True)
    righe = ["# Scoperta Eurolega su Diretta.it", ""]
    ids = json.loads((DATA / "ids.json").read_text()) if (DATA / "ids.json").exists() else {}
    ids.setdefault("seasons", {})
    if args.country and args.tournament:
        ids["country"], ids["tournament"] = args.country, args.tournament
        righe.append("- identificativi di paese e torneo forzati a mano: %s, %s" % (args.country, args.tournament))
    else:
        for p in PERCORSI_ARCHIVIO:
            st, h = D.http_get(D.BASE + p)
            righe.append("- archivio %s: HTTP %s, %d caratteri" % (p, st, len(h or "")))
            if st == 200 and h:
                D.CTX.sign = D.find_sign(h) or D.CTX.sign
                m = re.search(r'"tournament":"([A-Za-z0-9]{8})"', h)
                z = re.findall(r"ZB÷(\d+)", h)
                if m:
                    ids["tournament"] = m.group(1)
                    righe.append("  - torneo letto dalla pagina: %s (ZB visti: %s)" % (m.group(1), sorted(set(z))[:5]))
                    ids["country"] = (sorted(set(z))[0] if z else None) or "6"
                    break
        if not ids.get("tournament"):
            st, h = D.http_get(D.BASE + "/basket/europa/eurolega-2025-2026/risultati/")
            m = re.search(r'"tournament":"([A-Za-z0-9]{8})"', h or "")
            z = re.findall(r"ZB÷(\d+)", h or "")
            if m:
                ids["tournament"], ids["country"] = m.group(1), (sorted(set(z))[0] if z else "6")
                righe.append("- torneo letto dalla pagina stagione: %s" % m.group(1))
    if not ids.get("tournament"):
        righe.append("- ERRORE: torneo non trovato")
        scrivi(righe)
        return 1
    paese, torneo = str(ids["country"]), ids["tournament"]
    righe.append("- uso paese %s, torneo %s" % (paese, torneo))
    D.CTX.sign = D.CTX.sign or D.FEED_SIGN_DEFAULT
    trovati = {}
    lo, hi = args.scan_from, args.scan_to
    vuoti_di_fila = 0
    for sid in range(lo, hi + 1):
        st, recs = prova_feed(paese, torneo, str(sid))
        if recs:
            tss = sorted(int(r["AD"]) for r in recs if str(r.get("AD", "")).isdigit())
            if tss:
                lab = stagione_di(tss[len(tss) // 2])
                nomi = sorted({r.get("_stage") or "" for r in recs})[:2]
                trovati.setdefault(lab, []).append((sid, len(recs), nomi))
                righe.append("  - stagione numero %d: %d partite, data mediana %s -> %s, intestazioni %s" % (
                    sid, len(recs), D.datetime.datetime.fromtimestamp(tss[len(tss) // 2], D.datetime.timezone.utc).strftime("%Y-%m-%d"), lab, nomi))
        time.sleep(0.15)
    righe.append("")
    for lab in sorted(trovati):
        righe.append("- %s: candidati %s" % (lab, ", ".join("%d (%d partite)" % (a, b) for a, b, _ in trovati[lab])))
    for s in [x.strip() for x in args.seasons.split(",") if x.strip()]:
        c = trovati.get(s)
        if c:
            ids["seasons"][s] = str(max(c, key=lambda x: x[1])[0])
        else:
            righe.append("- stagione %s: NON trovata nella scansione %d-%d" % (s, lo, hi))
    for pair in filter(None, (args.season_ids or "").split(",")):
        k, v = pair.split("=")
        ids["seasons"][k.strip()] = v.strip()
        righe.append("- stagione %s forzata a mano: %s" % (k.strip(), v.strip()))
    (DATA / "ids.json").write_text(json.dumps(ids, indent=1, ensure_ascii=False), encoding="utf-8")
    righe += ["", "Identificativi salvati: %s" % json.dumps(ids, ensure_ascii=False)]
    scrivi(righe)
    return 0 if ids.get("seasons") else 1


def scrivi(righe):
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "scopri.md").write_text("\n".join(righe) + "\n", encoding="utf-8")
    print("\n".join(righe))


def estrai_quote_tutti_i_book(obj, game):
    """Come extract_odds del collector NBA, ma la partita si tiene anche senza quote bet365."""
    fo = ((obj or {}).get("data") or {}).get("findOddsByEventId")
    if not isinstance(fo, dict):
        return None
    D.CTX.book_names.update(D.bookmaker_names(fo))
    odds = fo.get("odds") or []
    hp, ap = game.get("hp"), game.get("ap")
    main = D.market_for(odds, D.BOOKMAKER_ID, D.SCOPE_SETS["full"], hp, ap)
    bk = {}
    for bid in sorted({str(o.get("bookmakerId")) for o in odds if o.get("bookmakerId") is not None}):
        cm = D.compact_market(D.market_for(odds, bid, D.SCOPES, hp, ap))
        if cm:
            bk[bid] = cm
    if main is None and not bk:
        return None
    out = {"ml": None, "ou": [], "ah": [], "sc": None, "scs": {}}
    if main:
        out.update(main)
    if bk:
        out["bk"] = bk
    out["v"] = D.ODDS_VERSION
    out["t"] = int(time.time())
    return out


def imposta(ids):
    D.COUNTRY_ID = str(ids["country"])
    D.TOURNAMENT_ID = ids["tournament"]
    D.SEASONS = dict(ids["seasons"])
    D.DATA_DIR = DATA
    D.extract_odds = estrai_quote_tutti_i_book
    D.CTX.pause = 0.7


def carica_ids():
    p = DATA / "ids.json"
    ids = {} if not p.exists() else json.loads(p.read_text(encoding="utf-8"))
    ids.setdefault("tournament", "YJaj0Opm")
    ids.setdefault("country", "6")
    ids.setdefault("seasons", {})
    for k, v in IDS_NOTI.items():
        ids["seasons"].setdefault(k, v)
    if not ids.get("tournament") or not ids.get("seasons"):
        raise SystemExit("ids.json incompleto: lanciare 'scopri' e leggere data/diretta_eurolega/scopri.md")
    return ids


def snapshot_due_eurolega(g, now):
    """Fotografie larghe: la prima appena la partita entra nelle 48 ore, poi una per ciascuna soglia (24h, 6h, 1h, 45, 25 e 15 minuti prima).
    Una fotografia fallita si ripete dopo un'ora."""
    if g.get("st") != D.STATUS_SCHEDULED or not g.get("ts"):
        return False
    h = (g["ts"] - now) / 3600.0
    if h <= 0 or h > 48:
        return False
    snaps = g.get("snaps") or []
    if not snaps:
        return True
    ultima = snaps[-1]
    if len(ultima) > 1 and ultima[1] is None and ultima[2] is None and now - ultima[0] >= 3600:
        return True
    h_ultima = (g["ts"] - ultima[0]) / 3600.0
    return any(h <= T < h_ultima for T in SOGLIE_FOTO)


def aggiorna(args):
    """Aggiornamento di routine della stagione in corso (lo lancia il coordinatore): calendario, risultati, quote finali delle partite
    finite e fotografie con orario delle prossime partite. Riusa run_update del collector NBA con calendario e cadenza dell'Eurolega."""
    originale = D.http_get

    def http(url, *a, **k):
        return originale(url.replace("/basket/usa/nba/calendario/", "/basket/europa/eurolega/calendario/"), *a, **k)
    D.http_get = http
    D.snapshot_due = snapshot_due_eurolega
    a = argparse.Namespace(max_minutes=args.max_minutes, max_games=args.max_games if args.max_games < 3000 else 40, sample_raw=0, seasons="")
    return D.run_update(a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["scopri", "storico", "export", "aggiorna"], default="scopri")
    ap.add_argument("--seasons", default=STAGIONI_DEFAULT)
    ap.add_argument("--max-games", type=int, default=3000)
    ap.add_argument("--max-minutes", type=int, default=270)
    ap.add_argument("--country", default="")
    ap.add_argument("--tournament", default="")
    ap.add_argument("--season-ids", default="", help="2025-26=123,2024-25=120")
    ap.add_argument("--scan-from", type=int, default=1)
    ap.add_argument("--scan-to", type=int, default=400)
    args = ap.parse_args()
    res = {"remaining": 0, "progress": 0}
    try:
        if args.mode == "scopri":
            rc = scopri(args)
            ids = json.loads((DATA / "ids.json").read_text()) if (DATA / "ids.json").exists() else {}
            if rc == 0:
                imposta(ids)
                # controllo: 3 partite finite per stagione con le quote di tutti i book
                for s in [x for x in args.seasons.split(",") if x in ids["seasons"]]:
                    arc = D.load_season(s)
                    arc["sid"] = ids["seasons"][s]
                    n, complete = D.fetch_season_games(arc)
                    D.log("Stagione %s: %d partite nell'elenco (%s)" % (s, len(arc["games"]), "completo" if complete else "INCOMPLETO"))
                    fin = sorted((g for g in arc["games"].values() if g.get("st") == D.STATUS_FINISHED), key=lambda g: g.get("ts") or 0)
                    for g in fin[:: max(1, len(fin) // 3)][:3]:
                        kind, odds = D.fetch_odds(g["id"], g)
                        D.log("  controllo %s %s-%s: %s, book con quote: %s" % (g["id"], g.get("hn"), g.get("an"), kind,
                                                                                 len((odds or {}).get("bk") or {})))
                    D.save_if_data(arc)
                D.log("Prova conclusa. Il passo successivo e' il modo 'storico'.")
            return rc
        ids = carica_ids()
        imposta(ids)
        if args.mode == "aggiorna":
            res = aggiorna(args)
        elif args.mode == "storico":
            a = argparse.Namespace(seasons=args.seasons, max_games=args.max_games, max_minutes=args.max_minutes, refresh_list=False,
                                   order="recent", per_season=0, sample_raw=3)
            res = D.run_backfill(a)
            D.export_csv()
            D.log("Partite ancora da controllare: %d" % res.get("remaining", 0))
        else:
            D.export_csv()
    except SystemExit:
        raise
    except Exception:
        D.log("ERRORE imprevisto:\n" + traceback.format_exc())
        return 1
    D.write_outputs(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
