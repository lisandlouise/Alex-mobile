#!/usr/bin/env python3
"""Ricostruisce le assenze storiche dai box score ESPN gia' scaricati (nessuna chiamata di rete).

Idea: ESPN non conserva lo storico degli infortuni, ma in ogni box score si vede chi ha giocato.
Per ogni squadra e partita, i giocatori di rotazione (primi 8 per minuti medi nelle ultime 10 partite
della stessa stagione) che non hanno giocato sono "assenti". Se ESPN scrive un motivo (DNP...) lo
riportiamo. E' una DEDUZIONE dalle assenze, non un infortunio ufficiale: per questo la colonna 'stato'.

Uscite:
  data/espn/assenze/AAAA-MM.csv   una riga per giocatore di rotazione assente
  data/espn/assenze/riepilogo.md  controlli e statistiche (leggere questo per primo)
"""
import csv, datetime, glob, json, os, sys
from collections import Counter, defaultdict, deque

ROOT = os.environ.get("ESPN_DIR", "data/espn")
OUT = os.path.join(ROOT, "assenze")
FINESTRA, ROTAZIONE, MIN_STORIA, MIN_MEDI = 10, 8, 5, 12.0


def stagione(d):
    y, m = int(d[:4]), int(d[5:7])
    return y if m >= 8 else y - 1


def minuti(v):
    try:
        return int(str(v).split(":")[0])
    except (ValueError, TypeError):
        return 0


def leggi_partite():
    viste, partite = set(), []
    for sub in ("box", "box_recenti"):
        for f in sorted(glob.glob(os.path.join(ROOT, sub, "*.jsonl"))):
            with open(f, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        g = json.loads(line)
                    except ValueError:
                        continue
                    if g.get("e") in viste:
                        continue
                    viste.add(g.get("e"))
                    partite.append(g)
    partite.sort(key=lambda g: (g.get("d", ""), g.get("e", "")))
    return partite


def main():
    nomi = {}
    try:
        nomi = json.load(open(os.path.join(ROOT, "giocatori.json"), encoding="utf-8"))
        nomi.update(json.load(open(os.path.join(ROOT, "giocatori_recenti.json"), encoding="utf-8")))
    except (OSError, ValueError):
        pass
    partite = leggi_partite()
    os.makedirs(OUT, exist_ok=True)
    storia = {}  # (stagione, squadra) -> deque di {pid: minuti}
    righe_mese = defaultdict(list)
    motivi, n_dnp, n_righe, n_senza_label = Counter(), 0, 0, 0
    n_team_games, n_valutati, n_assenze, n_con_motivo = 0, 0, 0, 0
    assenze_per_partita = Counter()
    for g in partite:
        labels = g.get("L") or []
        try:
            im = labels.index("MIN")
        except ValueError:
            n_senza_label += 1
            continue
        d, st = g.get("d", ""), stagione(g.get("d", "1970-01-01"))
        squadre = g.get("T") or []
        abbr = [t.get("t") for t in squadre]
        for i, t in enumerate(squadre):
            sq = t.get("t")
            opp = abbr[1 - i] if len(abbr) == 2 else ""
            casa = 1 if sq == g.get("h") else 0
            gioc, dnp_motivo = {}, {}
            for r in t.get("r", []):
                pid, nonGioca, motivo = r[0], r[2], r[3]
                n_righe += 1
                st_vals = r[4:]
                m = minuti(st_vals[im]) if len(st_vals) > im else 0
                if nonGioca:
                    n_dnp += 1
                    motivi[motivo or "(vuoto)"] += 1
                    dnp_motivo[pid] = motivo
                    m = 0
                gioc[pid] = m
            n_team_games += 1
            hist = storia.setdefault((st, sq), deque(maxlen=FINESTRA))
            if len(hist) >= MIN_STORIA:
                tot, cnt = Counter(), Counter()
                for h in hist:
                    for pid, mm in h.items():
                        tot[pid] += mm
                        cnt[pid] += 1
                n = len(hist)
                medi = {pid: tot[pid] / n for pid in tot}  # chi non c'era conta 0
                rot = [pid for pid, v in sorted(medi.items(), key=lambda x: -x[1])[:ROTAZIONE] if v >= MIN_MEDI]
                n_valutati += 1
                for pid in rot:
                    if gioc.get(pid, 0) == 0:
                        stato = "DNP" if pid in dnp_motivo else ("non_in_box" if pid not in gioc else "0_min")
                        mot = dnp_motivo.get(pid, "")
                        n_assenze += 1
                        n_con_motivo += 1 if mot else 0
                        assenze_per_partita[(g["e"], sq)] += 1
                        righe_mese[d[:7]].append([d, g["e"], sq, opp, casa, pid, nomi.get(pid, ""), round(medi[pid], 1), stato, mot])
            hist.append(gioc)
    for mese, righe in righe_mese.items():
        p = os.path.join(OUT, mese + ".csv")
        with open(p, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["data", "event", "squadra", "avversario", "casa", "pid", "nome", "min_medi_ultime10", "stato", "motivo_box"])
            w.writerows(righe)
    distr = Counter(assenze_per_partita.values())
    with open(os.path.join(OUT, "riepilogo.md"), "w", encoding="utf-8") as fh:
        fh.write("# Assenze dedotte dai box score ESPN\n\n")
        fh.write("Generato: %s UTC\n\n" % datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M"))
        fh.write("- Partite lette: %d (senza colonna MIN, scartate: %d)\n" % (len(partite), n_senza_label))
        fh.write("- Squadra-partita: %d, di cui valutate (>= %d partite di storia nella stagione): %d\n" % (n_team_games, MIN_STORIA, n_valutati))
        fh.write("- Righe giocatore lette: %d, segnate 'non gioca' da ESPN: %d (%.1f%%)\n" % (n_righe, n_dnp, 100.0 * n_dnp / max(1, n_righe)))
        fh.write("- Assenze di rotazione dedotte: %d, di cui con un motivo scritto da ESPN: %d\n" % (n_assenze, n_con_motivo))
        fh.write("- Rotazione = primi %d per minuti medi nelle ultime %d partite, con almeno %.0f minuti medi\n\n" % (ROTAZIONE, FINESTRA, MIN_MEDI))
        fh.write("## Squadra-partita per numero di assenti di rotazione\n")
        tot_g = max(1, n_valutati)
        zero = n_valutati - sum(distr.values())
        fh.write("- 0 assenti: %d (%.1f%%)\n" % (zero, 100.0 * zero / tot_g))
        for k in sorted(distr):
            fh.write("- %d assenti: %d (%.1f%%)\n" % (k, distr[k], 100.0 * distr[k] / tot_g))
        fh.write("\n## Motivi scritti da ESPN per chi non gioca (primi 40)\n")
        for mot, c in motivi.most_common(40):
            fh.write("- %s: %d\n" % (mot, c))
    print("Fatto: %d partite, %d assenze dedotte. Vedi %s/riepilogo.md" % (len(partite), n_assenze, OUT))


if __name__ == "__main__":
    main()
