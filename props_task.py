#!/usr/bin/env python3
"""Lista props punti giornaliera. Il coordinatore lo chiama ogni ~5 minuti; decide da solo quando lavorare:
  - 'serata': dalle 18:00 italiane, una volta al giorno (data USA), se c'e' ancora una partita da giocare;
  - 'pre'   : fra 5 e 65 minuti prima dell'inizio della PRIMA partita della giornata, una volta.
Ogni lista va in data/props/liste/lista_AAAA-MM-GG_HHMMZ.csv (con gli ingressi usati accanto). Serve data/props/modello.pkl
(creato dal workflow 'Allena modello props'). Crea anche data/props/quote_manuali.csv (solo intestazione) se manca.
Esce sempre con 0."""
import datetime, json, os, pathlib, subprocess, sys, tempfile, time, traceback
from zoneinfo import ZoneInfo

import registro_totale as T
import props_dati as D

PROPS = pathlib.Path(os.environ.get("PROPS_DIR", "data/props"))
ROME = ZoneInfo("Europe/Rome")
MODELLO = PROPS / "modello.pkl"
STATO = PROPS / "stato.json"
HEAD_QUOTE = "data,giocatore,soglia,bookmaker,quota,orario\n"


def log(m):
    print(m, flush=True)


def carica_stato():
    try:
        return json.loads(STATO.read_text(encoding="utf-8"))
    except Exception:
        return {}


def esegui(now, motivo, giorno):
    sigla = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).strftime("%Y-%m-%d_%H%MZ")
    liste = PROPS / "liste"
    liste.mkdir(parents=True, exist_ok=True)
    out = liste / ("lista_%s.csv" % sigla)
    p_oggi, p_fuori = liste / ("ingresso_partite_%s.csv" % sigla), liste / ("ingresso_fuori_%s.csv" % sigla)
    with tempfile.TemporaryDirectory() as tmp:
        box = os.path.join(tmp, "box_giocatori.csv")
        D.cmd_box(box, True)
        n = D.cmd_oggi(str(p_oggi), str(p_fuori), now)
        if not n:
            log("props: nessuna partita da giocare, niente lista")
            return False
        cmd = [sys.executable, "modello_punti.py", "prevedi", "--box", box, "--modello", str(MODELLO),
               "--oggi", str(p_oggi), "--fuori", str(p_fuori), "--out", str(out)]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        tail = " | ".join([l for l in (r.stdout + r.stderr).strip().split("\n") if l.strip()][-3:])[:400]
        log("props (%s): codice %s - %s" % (motivo, r.returncode, tail))
        return r.returncode == 0


def main():
    now = time.time()
    PROPS.mkdir(parents=True, exist_ok=True)
    qm = PROPS / "quote_manuali.csv"
    if not qm.exists():
        qm.write_text(HEAD_QUOTE, encoding="utf-8")
    d_us = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).astimezone(T.ET).date()
    evs = [e for e in (T.espn_giorno(d_us) or []) if e["state"] == "pre" and e["start"] > now]
    if not evs:
        return
    primo = min(e["start"] for e in evs)
    local = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).astimezone(ROME)
    st = carica_stato()
    g = st.setdefault(d_us.isoformat(), {})
    motivi = []
    if "serata" not in g and local.hour >= 18:
        motivi.append("serata")
    if "pre" not in g and 5 * 60 <= primo - now <= 65 * 60:
        motivi.append("pre")
    if not motivi:
        return
    if not MODELLO.exists():
        if not g.get("avviso_modello"):
            log("props: manca data/props/modello.pkl - lancia il workflow 'Allena modello props'")
            g["avviso_modello"] = 1
            STATO.write_text(json.dumps(st), encoding="utf-8")
        return
    g["tentativi"] = g.get("tentativi", 0) + 1
    if g["tentativi"] > 6:
        return
    ok = esegui(now, "+".join(motivi), d_us)
    if ok:
        for m in motivi:
            g[m] = int(now)
    eta = (now - MODELLO.stat().st_mtime) / 86400
    if eta > 35:
        log("props: il modello ha %.0f giorni, conviene rilanciare 'Allena modello props'" % eta)
    STATO.write_text(json.dumps(st), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
