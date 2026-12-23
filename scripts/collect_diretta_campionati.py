#!/usr/bin/env python3
"""Campionati nazionali delle squadre di Eurolega da Diretta.it: SOLO risultati e orari (niente quote).

Richiesta: claude/eurolega-primo-controllo.md / approfondimento 23/12/2026. Serve per calcolare riposo e viaggi reali.
Campionati: Spagna ACB, Turchia Super Lig, Grecia, Lega Adriatica (ABA), Israele, Francia LNB, Germania BBL,
Lituania LKL, Italia Serie A, Russia VTB (fino al 2021-22). Stagioni 2015-16 -> oggi.

Riusa il codice del collector NBA (scripts/collect_diretta_nba.py): stessa lettura del feed, stesso formato partita.

Modi:
  scopri    per ogni campionato trova su Diretta.it l'indirizzo, il torneo e il paese (prova piu' nomi possibili),
            controlla che le stagioni note rispondano e, se non rispondono, le cerca con una scansione.
            Scrive data/campionati/ids.json e data/campionati/scopri.md (leggere questo per primo).
  storico   scarica tutte le stagioni di tutti i campionati trovati (poche pagine per stagione, riprende da solo)
  aggiorna  solo la stagione in corso (lo lancia il coordinatore)
  export    scrive data/campionati/partite.csv (un solo file: data, ora, campionato, casa, ospite, punteggio)

Solo libreria standard. Nessun archivio viene mai svuotato.
"""
import argparse, csv, importlib.util, json, pathlib, re, sys, time, traceback

QUI = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("nba", str(QUI / "collect_diretta_nba.py"))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)

DATA = pathlib.Path("data/campionati")

# nome interno, paese su Diretta.it, nomi possibili dell'indirizzo (si prova in ordine), parole per riconoscerlo nell'elenco del paese
LEGHE = [
    ("ACB", "spagna", ["acb"], r"^acb$"),
    ("BSL", "turchia", ["super-lig", "super-ligi", "bsl"], r"super-?lig"),
    ("GRECIA", "grecia", ["super-league", "basket-league", "a1", "greek-basket-league"], r"(basket-league|super-league|^a1$)"),
    ("ABA", "europa", ["admiralbet-aba-league", "aba-league", "lega-adriatica", "adriatic-league"], r"aba-league|adriatic"),
    ("ISRAELE", "israele", ["super-league", "winner-league", "premier-league", "ligat-winner"], r"(super-league|winner|premier)"),
    ("LNB", "francia", ["lnb", "betclic-elite", "pro-a", "elite"], r"^(lnb|betclic-elite|pro-a)$"),
    ("BBL", "germania", ["bbl"], r"^bbl$"),
    ("LKL", "lituania", ["lkl"], r"^lkl$"),
    ("SERIEA", "italia", ["lega-a", "serie-a", "lba"], r"(lega-a|serie-a|^lba$)"),
    ("VTB", "russia", ["vtb-united-league", "vtb-league", "vtb", "united-league"], r"vtb|united-league"),
]
STAGIONI = ["2015-16", "2016-17", "2017-18", "2018-19", "2019-20", "2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26", "2026-27"]
# numeri delle stagioni su Diretta.it (gli stessi per NBA ed Eurolega; trovati con la scansione del 21/12)
IDS_NOTI = {"2014-15": "160", "2015-16": "165", "2016-17": "167", "2017-18": "168", "2018-19": "169", "2019-20": "170",
            "2020-21": "171", "2021-22": "172", "2022-23": "176", "2023-24": "183", "2024-25": "184", "2025-26": "187", "2026-27": "190"}
PAUSA = 0.4


def log(m):
    D.log(m)


def stagione_di(ts):
    d = D.datetime.datetime.fromtimestamp(ts, D.datetime.timezone.utc)
    y = d.year if d.month >= 8 else d.year - 1
    return "%d-%02d" % (y, (y + 1) % 100)


def feed_url(paese, torneo, sid, parte):
    return "%s/x/feed/tr_%s_%s_%s_%s_%d_1_it_1" % (D.BASE, D.SPORT_ID, paese, torneo, sid, parte)


def leggi_feed(paese, torneo, sid, parte):
    st, text = D.http_get(feed_url(paese, torneo, sid, parte), headers=D.feed_headers(), attempts=3)
    if st != 200:
        return st, []
    return st, D.parse_feed(text)


def mediana_stagione(recs):
    tss = sorted(int(r["AD"]) for r in recs if str(r.get("AD", "")).isdigit())
    return stagione_di(tss[len(tss) // 2]) if tss else None


def candidati_id(html):
    """Possibili coppie (paese, torneo) nel testo di una pagina."""
    out = []
    torneo = re.findall(r'"tournament":"([A-Za-z0-9]{8})"', html or "")
    zb = sorted(set(re.findall(r"ZB÷(\d+)", html or "")))
    for c, t in re.findall(r"ZH÷(\d+)_([A-Za-z0-9]{8})", html or ""):
        out.append((c, t))
    for t in torneo:
        for c in zb:
            out.append((c, t))
    uniq = []
    for x in out:
        if x not in uniq:
            uniq.append(x)
    return uniq[:12], torneo, zb


def trova_lega(nome, paese, slugs, regex, righe):
    """Ritorna dict con slug, country, tournament oppure None."""
    provati = []
    cand_slug = list(slugs)
    elenco = None
    for tentativo in range(2):
        for slug in cand_slug:
            if slug in provati:
                continue
            provati.append(slug)
            st, h = D.http_get("%s/basket/%s/%s/" % (D.BASE, paese, slug), attempts=2)
            righe.append("  - prova /basket/%s/%s/: HTTP %s, %d caratteri" % (paese, slug, st, len(h or "")))
            if st != 200 or not h:
                continue
            D.CTX.sign = D.find_sign(h) or D.CTX.sign
            cands, torneo, zb = candidati_id(h)
            righe.append("    coppie (paese, torneo) viste: %s" % cands[:6])
            for c, t in cands:
                ok = False
                for sid in (IDS_NOTI["2025-26"], IDS_NOTI["2024-25"], IDS_NOTI["2023-24"]):
                    st2, recs = leggi_feed(c, t, sid, 0)
                    time.sleep(PAUSA)
                    if recs:
                        ok = True
                        righe.append("    OK: paese %s torneo %s risponde per la stagione numero %s (%d partite, %s)" % (
                            c, t, sid, len(recs), mediana_stagione(recs)))
                        break
                if ok:
                    return {"slug": slug, "country": c, "tournament": t}
        if tentativo == 0:
            # se nessun nome noto funziona, si legge l'elenco dei campionati del paese e si cercano nomi simili
            st, h = D.http_get("%s/basket/%s/" % (D.BASE, paese), attempts=2)
            slug_visti = sorted(set(re.findall(r"/basket/%s/([a-z0-9-]+)/" % paese, h or "")))
            righe.append("  - pagina del paese /basket/%s/: HTTP %s, indirizzi visti: %s" % (paese, st, slug_visti[:40]))
            cand_slug = [s for s in slug_visti if re.search(regex, s)]
            righe.append("    simili a %s: %s" % (nome, cand_slug))
    return None


def scrivi(righe):
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "scopri.md").write_text("\n".join(righe) + "\n", encoding="utf-8")
    print("\n".join(righe))


def carica_ids():
    p = DATA / "ids.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def salva_ids(ids):
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "ids.json").write_text(json.dumps(ids, indent=1, ensure_ascii=False), encoding="utf-8")


def scansione(paese, torneo, lo=1, hi=400):
    """{etichetta stagione: (numero, partite)} provando tutti i numeri."""
    trovati = {}
    for sid in range(lo, hi + 1):
        st, recs = leggi_feed(paese, torneo, str(sid), 0)
        if recs:
            lab = mediana_stagione(recs)
            if lab and (lab not in trovati or len(recs) > trovati[lab][1]):
                trovati[lab] = (str(sid), len(recs))
        time.sleep(0.15)
    return trovati


def scopri(args):
    righe = ["# Scoperta campionati nazionali su Diretta.it", ""]
    ids = carica_ids()
    for nome, paese, slugs, regex in LEGHE:
        righe.append("## %s (%s)" % (nome, paese))
        info = ids.get(nome) or {}
        if not info.get("tournament"):
            tr = trova_lega(nome, paese, slugs, regex, righe)
            if not tr:
                righe.append("- NON TROVATO: nessun indirizzo ha risposto con partite. Guardare le righe sopra.")
                righe.append("")
                continue
            info = {"paese": paese, **tr, "seasons": {}}
        info.setdefault("seasons", {})
        # controllo delle stagioni note
        mancanti = []
        for s in STAGIONI:
            sid = info["seasons"].get(s) or IDS_NOTI.get(s)
            if not sid:
                mancanti.append(s)
                continue
            st, recs = leggi_feed(info["country"], info["tournament"], sid, 0)
            time.sleep(PAUSA)
            lab = mediana_stagione(recs) if recs else None
            if recs and lab == s:
                info["seasons"][s] = sid
                righe.append("- %s: numero %s, %d partite nella pagina piu' recente" % (s, sid, len(recs)))
            elif recs and lab != s:
                righe.append("- %s: numero %s risponde ma con date di %s -> da cercare" % (s, sid, lab))
                mancanti.append(s)
            else:
                righe.append("- %s: numero %s senza partite (HTTP %s) -> da cercare" % (s, sid, st))
                mancanti.append(s)
        if mancanti and not args.no_scan:
            # niente scansione se il campionato non esisteva proprio (es. VTB dopo il 2021-22): la fa il confronto con gli altri risultati
            righe.append("- scansione dei numeri 1-400 per le stagioni %s ..." % ", ".join(mancanti))
            tr = scansione(info["country"], info["tournament"])
            for s in mancanti:
                if s in tr:
                    info["seasons"][s] = tr[s][0]
                    righe.append("  - %s trovata: numero %s (%d partite)" % (s, tr[s][0], tr[s][1]))
                else:
                    righe.append("  - %s: non esiste su Diretta.it per questo campionato" % s)
        ids[nome] = info
        salva_ids(ids)
        righe.append("")
    trovate = [n for n, _, _, _ in LEGHE if ids.get(n, {}).get("seasons")]
    righe.append("Campionati con dati: %s" % ", ".join(trovate))
    righe.append("Campionati NON trovati: %s" % (", ".join(n for n, _, _, _ in LEGHE if n not in trovate) or "nessuno"))
    scrivi(righe)
    return 0 if trovate else 1


def percorso(nome, s):
    return DATA / nome / ("%s.json" % s)


def carica_stagione(nome, s):
    p = percorso(nome, s)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            raise SystemExit("ERRORE: archivio %s illeggibile (%s). Nessuna modifica fatta." % (p, e))
    return {"lega": nome, "season": s, "games": {}}


def salva_stagione(nome, s, arc):
    if not arc["games"]:
        return
    p = percorso(nome, s)
    p.parent.mkdir(parents=True, exist_ok=True)
    games = sorted(arc["games"].values(), key=lambda g: (g.get("ts") or 0, g["id"]))
    out = {"lega": nome, "season": s, "sid": arc.get("sid"), "games": {g["id"]: g for g in games}}
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(p)


def scarica_stagione(nome, info, s, sid):
    arc = carica_stagione(nome, s)
    arc["sid"] = sid
    nuove = 0
    for parte in range(40):
        st, recs = leggi_feed(info["country"], info["tournament"], sid, parte)
        if st != 200:
            log("ERRORE HTTP %s: %s %s parte %d" % (st, nome, s, parte))
            return len(arc["games"]), False
        if not recs:
            break
        nuove += D.upsert(arc, recs)
        time.sleep(PAUSA)
    salva_stagione(nome, s, arc)
    return len(arc["games"]), True


def scarica(args, solo_corrente=False):
    ids = carica_ids()
    if not ids:
        log("ERRORE: data/campionati/ids.json non c'e': lanciare prima 'scopri'")
        return 1
    stagioni = [x.strip() for x in args.seasons.split(",") if x.strip()] if args.seasons else list(STAGIONI)
    if solo_corrente:
        stagioni = [D.season_label()]
    errori = 0
    t0 = time.time()
    for nome, _, _, _ in LEGHE:
        info = ids.get(nome)
        if not info or not info.get("tournament"):
            continue
        for s in stagioni:
            if time.time() - t0 > args.max_minutes * 60:
                log("Tempo massimo raggiunto: si riprende al prossimo giro")
                export_csv()
                return 0
            sid = info.get("seasons", {}).get(s) or (IDS_NOTI.get(s) if solo_corrente else None)
            if not sid:
                continue
            if not solo_corrente and percorso(nome, s).exists() and s != D.season_label() and not args.rifai:
                continue
            n, ok = scarica_stagione(nome, info, s, sid)
            log("%s %s: %d partite%s" % (nome, s, n, "" if ok else " (INCOMPLETA)"))
            errori += 0 if ok else 1
    export_csv()
    return 0 if errori == 0 else 1


def export_csv():
    righe = []
    for nome, _, _, _ in LEGHE:
        for f in sorted((DATA / nome).glob("*.json")) if (DATA / nome).exists() else []:
            try:
                arc = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            for g in arc.get("games", {}).values():
                ts = g.get("ts")
                if not ts:
                    continue
                dt = D.datetime.datetime.fromtimestamp(ts, D.ROME)
                utc = D.datetime.datetime.fromtimestamp(ts, D.datetime.timezone.utc)
                fin = g.get("st") == D.STATUS_FINISHED
                righe.append([dt.strftime("%Y-%m-%d"), dt.strftime("%H:%M"), nome, arc.get("season"), g.get("stg") or "",
                              g.get("hn") or "", g.get("an") or "",
                              g.get("hs") if fin and g.get("hs") is not None else "", g.get("as") if fin and g.get("as") is not None else "",
                              g.get("st"), g.get("hid") or "", g.get("aid") or "", g["id"], utc.strftime("%Y-%m-%dT%H:%M:%SZ"), ts])
    righe.sort(key=lambda r: (r[14], r[12]))
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = DATA / "partite.csv.tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["data", "ora", "campionato", "stagione", "fase", "casa", "ospite", "punteggio_casa", "punteggio_ospite",
                    "stato", "id_squadra_casa", "id_squadra_ospite", "id_partita", "inizio_utc", "ts"])
        w.writerows(righe)
    tmp.replace(DATA / "partite.csv")
    # riepilogo per controllo
    conta = {}
    for r in righe:
        k = (r[2], r[3])
        c = conta.setdefault(k, [0, 0])
        c[0] += 1
        c[1] += 1 if r[7] != "" else 0
    md = ["# Campionati nazionali: partite per campionato e stagione", "", "Totale righe: %d" % len(righe), "",
          "| campionato | stagione | partite | con risultato |", "|---|---|---|---|"]
    for (n, s), (a, b) in sorted(conta.items()):
        md.append("| %s | %s | %d | %d |" % (n, s, a, b))
    (DATA / "riepilogo.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log("partite.csv: %d righe" % len(righe))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["scopri", "storico", "aggiorna", "export"], default="scopri")
    ap.add_argument("--seasons", default="")
    ap.add_argument("--max-minutes", type=int, default=120)
    ap.add_argument("--no-scan", action="store_true")
    ap.add_argument("--rifai", action="store_true", help="riscarica anche le stagioni gia' presenti")
    args = ap.parse_args()
    try:
        if args.mode == "scopri":
            rc = scopri(args)
            if rc == 0:
                args.seasons = ""
                rc = scarica(args)
            return rc
        if args.mode == "storico":
            return scarica(args)
        if args.mode == "aggiorna":
            args.max_minutes = min(args.max_minutes, 6)
            return scarica(args, solo_corrente=True)
        export_csv()
        return 0
    except SystemExit:
        raise
    except Exception:
        log("ERRORE imprevisto:\n" + traceback.format_exc())
        return 1
    finally:
        D.write_outputs({"remaining": 0, "progress": 0})


if __name__ == "__main__":
    sys.exit(main())
