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
STAGIONI_DEFAULT = "2021-22,2022-23,2023-24,2024-25,2025-26"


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


def stagioni_costruite(seasons):
    """{etichetta: percorso} costruiti a mano, es. 2024-25 -> /basket/europa/eurolega-2024-2025/. Servono perche' la
    pagina archivio di Diretta.it carica l'elenco delle stagioni con JavaScript: nel testo scaricato i link non ci sono
    (verificato il 21/12/2026), mentre le pagine delle singole stagioni rispondono."""
    out = {}
    for s in [x.strip() for x in (seasons or "").split(",") if x.strip()]:
        m = re.match(r"^(\d{4})-(\d{2})$", s)
        if m:
            a1 = int(m.group(1))
            out[s] = "/basket/europa/eurolega-%d-%d/" % (a1, a1 + 1)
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


def scopri(args):
    DATA.mkdir(parents=True, exist_ok=True)
    righe = ["# Scoperta Eurolega su Diretta.it", ""]
    html, usata, prima = "", None, ""
    for p in PERCORSI_ARCHIVIO:
        st, h = D.http_get(D.BASE + p)
        righe.append("- archivio %s: HTTP %s, %d caratteri" % (p, st, len(h or "")))
        if st == 200 and not prima:
            prima = h
        if st == 200 and estrai_link_stagioni(h):
            html, usata = h, p
            break
    if html:
        stagioni = estrai_link_stagioni(html)
        righe.append("- stagioni trovate nell'archivio: %s" % ", ".join(sorted(stagioni)))
    elif prima:
        html = prima
        stagioni = stagioni_costruite(args.seasons)
        righe.append("- l'archivio non ha link alle stagioni nel testo (li carica con JavaScript): uso gli indirizzi "
                     "costruiti %s" % ", ".join("%s=%s" % kv for kv in sorted(stagioni.items())))
    else:
        righe.append("- ERRORE: pagina archivio non raggiungibile. Controllare l'indirizzo dell'archivio.")
        scrivi(righe)
        return 1
    D.CTX.sign = D.find_sign(html) or D.CTX.sign
    ids = json.loads((DATA / "ids.json").read_text()) if (DATA / "ids.json").exists() else {"seasons": {}}
    voluti = [s.strip() for s in args.seasons.split(",") if s.strip()]
    for s in voluti:
        if s not in stagioni:
            righe.append("- stagione %s: NON trovata nell'archivio" % s)
            continue
        trovato = False
        for suffisso in ("risultati/", ""):
            st, h = D.http_get(D.BASE + stagioni[s] + suffisso)
            righe.append("- %s%s: HTTP %s, %d caratteri" % (stagioni[s], suffisso, st, len(h or "")))
            if st != 200:
                continue
            ind = indizi_id(h)
            recs = D.parse_feed(h)
            righe.append("  - indizi: %s; record partita nella pagina: %d" % (json.dumps(ind, ensure_ascii=False), len(recs)))
            (DATA / "prova").mkdir(exist_ok=True)
            (DATA / "prova" / ("pagina_%s.txt" % s)).write_text((h or "")[:150000], encoding="utf-8")
            combos = [(p, t, sid) for (p, t, sid) in ind["tr"]]
            tornei = ind["ZC"] or sorted({t for _, t, _ in ind["tr"]})
            sids = ind["ZB"] or sorted({x for _, _, x in ind["tr"]})
            paesi = sorted({p for p, _, _ in ind["tr"]}) or PAESE_CANDIDATI
            for p in paesi:
                for t in tornei:
                    for sid in sids:
                        if (p, t, sid) not in combos:
                            combos.append((p, t, sid))
            for (p, t, sid) in combos[:40]:
                stf, rf = prova_feed(p, t, sid)
                nomi = {r.get("_stage") for r in rf if r.get("_stage")}
                righe.append("  - prova feed paese=%s torneo=%s stagione=%s: HTTP %s, %d partite, intestazioni %s" % (p, t, sid, stf, len(rf), sorted(nomi)[:3]))
                if rf and any(re.search(r"eurolega|euroleague", (n or ""), re.I) for n in nomi):
                    ids["country"], ids["tournament"] = p, t
                    ids["seasons"][s] = sid
                    righe.append("  - OK: %s -> paese %s, torneo %s, stagione %s" % (s, p, t, sid))
                    trovato = True
                    break
            if trovato:
                break
        if not trovato and not args.country:
            righe.append("- stagione %s: identificativi NON trovati automaticamente (vedere sopra)" % s)
    if args.country and args.tournament:
        ids["country"], ids["tournament"] = args.country, args.tournament
        for pair in filter(None, (args.season_ids or "").split(",")):
            k, v = pair.split("=")
            ids["seasons"][k.strip()] = v.strip()
        righe.append("- identificativi forzati a mano: %s" % json.dumps(ids))
    (DATA / "ids.json").write_text(json.dumps(ids, indent=1, ensure_ascii=False), encoding="utf-8")
    righe.append("")
    righe.append("Identificativi salvati: %s" % json.dumps(ids, ensure_ascii=False))
    scrivi(righe)
    return 0 if ids.get("tournament") and ids.get("seasons") else 1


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
    if not p.exists():
        raise SystemExit("ids.json mancante: lanciare prima il modo 'scopri'")
    ids = json.loads(p.read_text(encoding="utf-8"))
    if not ids.get("tournament") or not ids.get("seasons"):
        raise SystemExit("ids.json incompleto: lanciare 'scopri' e leggere data/diretta_eurolega/scopri.md")
    return ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["scopri", "storico", "export"], default="scopri")
    ap.add_argument("--seasons", default=STAGIONI_DEFAULT)
    ap.add_argument("--max-games", type=int, default=3000)
    ap.add_argument("--max-minutes", type=int, default=270)
    ap.add_argument("--country", default="")
    ap.add_argument("--tournament", default="")
    ap.add_argument("--season-ids", default="", help="2025-26=123,2024-25=120")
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
        if args.mode == "storico":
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
