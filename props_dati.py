#!/usr/bin/env python3
"""Prepara i file di ingresso di modello_punti.py (nessuna chiamata di rete salvo il calendario ESPN per 'oggi').

  python props_dati.py box     --out box_giocatori.csv [--stagione-corrente]
  python props_dati.py mercato --out mercato_storico.csv        (da data/diretta_nba/flat.csv)
  python props_dati.py oggi    --out-partite partite_oggi.csv --out-fuori fuori_oggi.csv
"""
import argparse, csv, datetime, json, os, re, statistics, time
from zoneinfo import ZoneInfo

import registro_totale as T
from pacchetto_analisi import COLONNE, scrivi_box
from ricostruisci_assenze import ROOT, leggi_partite, filtra_nba
from registro import key

ET = ZoneInfo("America/New_York")
FLAT = os.environ.get("FLAT_CSV", "data/diretta_nba/flat.csv")


def nomi_giocatori():
    nomi = {}
    for fn in ("giocatori.json", "giocatori_recenti.json"):
        try:
            nomi.update(json.load(open(os.path.join(ROOT, fn), encoding="utf-8")))
        except (OSError, ValueError):
            pass
    return nomi


def cmd_box(out, solo_corrente):
    partite, _ = filtra_nba(leggi_partite())
    da = ""
    if solo_corrente:
        oggi = datetime.datetime.now(datetime.timezone.utc)
        da = "%d-08-01" % (oggi.year if oggi.month >= 8 else oggi.year - 1)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLONNE)
        n = scrivi_box(w, partite, nomi_giocatori(), da)
    print("box: %d righe -> %s" % (n, out))


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def num(x):
    try:
        return float(x)
    except (ValueError, TypeError):
        return None


def handicap_squadra(abs_linea, ml_h, ml_a):
    """Handicap dal punto di vista della CASA: negativo se favorita (sceglie il segno dalla quota testa a testa)."""
    if abs_linea is None:
        return None
    if ml_h is None or ml_a is None or ml_h == ml_a:
        return -abs_linea
    return -abs_linea if ml_h < ml_a else abs_linea


def cmd_mercato(out):
    mappa = {}
    for g in leggi_partite():
        if g.get("hn") and g.get("h"):
            mappa[key(g["hn"])] = g["h"]
        if g.get("an") and g.get("a"):
            mappa[key(g["an"])] = g["a"]
    righe, scartate = [], 0
    with open(FLAT, encoding="utf-8") as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames or []
        ou = [c for c in cols if re.match(r"^bk\d+_ou_close_line$", c)]
        ah = [c for c in cols if re.match(r"^bk\d+_ah_close_line$", c)]
        mh = [c for c in cols if re.match(r"^bk\d+_ml_h_close$", c)]
        ma = [c for c in cols if re.match(r"^bk\d+_ml_a_close$", c)]
        for r in rd:
            ts = num(r.get("ts"))
            sh, sa = mappa.get(key(r.get("home"))), mappa.get(key(r.get("away")))
            if not ts or not sh or not sa:
                scartate += 1
                continue
            tot = med([num(r.get(c)) for c in ou])
            h_abs = med([abs(x) for x in (num(r.get(c)) for c in ah) if x is not None])
            ml_h, ml_a = med([num(r.get(c)) for c in mh]), med([num(r.get(c)) for c in ma])
            hc = handicap_squadra(h_abs, ml_h, ml_a)
            d = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).astimezone(ET).date().isoformat()
            righe.append([d, sh, "" if tot is None else tot, "" if hc is None else hc])
            righe.append([d, sa, "" if tot is None else tot, "" if hc is None else -hc])
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["data", "squadra", "totale", "handicap"])
        w.writerows(righe)
    print("mercato: %d righe (%d partite scartate perche' senza squadre note) -> %s" % (len(righe), scartate, out))


def mercato_oggi(e, now):
    """(totale, handicap casa) dalle ultime quote Diretta di tutti i book: mediane."""
    did = T.diretta_id(e["home"], e["away"], e["start"])
    live = T.live_ultima(did, now)
    if not live:
        return None, None
    vals = [v for v in live[1].values() if len(v) > 4]
    tot = med([num(v[2]) for v in vals])
    h_abs = med([abs(x) for x in (num(v[5]) if len(v) > 5 else None for v in vals) if x is not None])
    hc = handicap_squadra(h_abs, med([num(v[0]) for v in vals]), med([num(v[1]) for v in vals]))
    return tot, hc


def cmd_oggi(out_partite, out_fuori, now=None):
    now = now or time.time()
    d = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).astimezone(ET).date()
    evs = [e for e in (T.espn_giorno(d) or []) if e["state"] == "pre" and e["start"] > now]
    inj, ts, _ = T.leggi_infortuni()
    rot = T.stato_rotazione(now)
    righe = []
    for e in evs:
        tot, hc = mercato_oggi(e, now)
        for sq, opp, casa in ((e["ha"], e["aa"], 1), (e["aa"], e["ha"], 0)):
            a = T.assenze_squadra(rot, inj, sq) or {"min_nuovi": 0, "min_noti": 0}
            h = "" if hc is None else (hc if casa else -hc)
            righe.append([d.isoformat(), sq, opp, casa, "" if tot is None else tot, h, round(a["min_nuovi"], 1), round(a["min_noti"], 1)])
    with open(out_partite, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["data", "squadra", "avversario", "casa", "totale", "handicap", "minuti_persi_nuovi", "minuti_persi_noti"])
        w.writerows(righe)
    fuori = sorted(pid for pid, c in inj.items() if c == "out")
    with open(out_fuori, "w", encoding="utf-8", newline="") as f:
        f.write("pid\n" + "".join(p + "\n" for p in fuori))
    print("oggi: %d partite, %d squadre, %d giocatori OUT" % (len(evs), len(righe), len(fuori)))
    return len(evs)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("azione", choices=["box", "mercato", "oggi"])
    ap.add_argument("--out")
    ap.add_argument("--out-partite")
    ap.add_argument("--out-fuori")
    ap.add_argument("--stagione-corrente", action="store_true")
    a = ap.parse_args()
    if a.azione == "box":
        cmd_box(a.out, a.stagione_corrente)
    elif a.azione == "mercato":
        cmd_mercato(a.out)
    else:
        cmd_oggi(a.out_partite, a.out_fuori)
