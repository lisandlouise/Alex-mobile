#!/usr/bin/env python3
"""Ricostruisce le assenze storiche dai box score ESPN gia' scaricati (nessuna chiamata di rete). Versione 2.

ESPN non conserva lo storico degli infortuni, ma ogni box score dice chi ha giocato.
Per ogni squadra e partita, i giocatori di ROTAZIONE (primi 8 per minuti medi, con almeno 15 minuti medi,
calcolati sulle ultime 10 partite GIOCATE con quella squadra nella stessa stagione) che non hanno giocato
sono "assenti". Un giocatore resta assente finche' non rigioca (le assenze lunghe non spariscono) e smette
di contare per la vecchia squadra quando compare in un box di un'altra squadra (scambio).
E' una DEDUZIONE dalle assenze, non un infortunio ufficiale.

Uscite in data/espn/assenze/:
  AAAA-MM.csv            una riga per giocatore di rotazione assente in quella partita
  partite_squadra.csv    una riga per squadra e partita: quanti assenti e quanti minuti medi persi
  riepilogo.md           controlli e statistiche (leggere questo per primo)
"""
import csv, datetime, glob, json, os
from collections import Counter, defaultdict, deque

ROOT = os.environ.get("ESPN_DIR", "data/espn")
OUT = os.path.join(ROOT, "assenze")
FINESTRA, ROTAZIONE, MIN_STORIA, MIN_MEDI, MIN_GIOCATE = 10, 8, 5, 15.0, 3

TIPI = [("COACH", "scelta_tecnica"), ("REST", "riposo"), ("SUSPEND", "sospeso"), ("PERSONAL", "personale"),
        ("NOT WITH TEAM", "non_con_squadra"), ("DID NOT DRESS", "non_vestito"),
        ("ILLNESS", "malattia"), ("COVID", "malattia"), ("HEALTH & SAFETY", "malattia"), ("PROTOCOL", "malattia")]
CORPO = ("ANKLE", "KNEE", "FOOT", "HAMSTRING", "CALF", "BACK", "HIP", "SHOULDER", "THUMB", "TOE", "ACHILLES", "WRIST",
         "HAND", "FINGER", "ELBOW", "GROIN", "QUAD", "THIGH", "NECK", "RIB", "HEAD", "CONCUSSION", "INJURY", "SPRAIN",
         "STRAIN", "SORE", "CONTUSION", "FRACTURE", "SURGERY", "TENDON", "RECONDITIONING", "MANAGEMENT", "LEG", "ARM",
         "SHIN", "EYE", "NOSE", "FACE", "ABDOM", "OBLIQUE", "FLU")


def tipo_motivo(m):
    if not m:
        return "ignoto"
    u = m.upper()
    for k, v in TIPI:
        if k in u:
            return v
    if any(k in u for k in CORPO):
        return "infortunio"
    return "altro"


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
    for fn in ("giocatori.json", "giocatori_recenti.json"):
        try:
            nomi.update(json.load(open(os.path.join(ROOT, fn), encoding="utf-8")))
        except (OSError, ValueError):
            pass
    partite = leggi_partite()
    os.makedirs(OUT, exist_ok=True)
    stato_stag, n_partite_sq = None, Counter()
    giocatori = {}  # pid -> dict(team, mins deque, streak, last_date, last_reason)
    righe_mese = defaultdict(list)
    righe_sq = []
    motivi, tipi_ct = Counter(), Counter()
    n_dnp = n_righe = n_senza_label = n_valutati = n_assenze = n_lunghe = 0
    distr = Counter()
    for g in partite:
        labels = g.get("L") or []
        try:
            im = labels.index("MIN")
        except ValueError:
            n_senza_label += 1
            continue
        d = g.get("d", "1970-01-01")
        st = stagione(d)
        if st != stato_stag:  # nuova stagione: si riparte da zero
            stato_stag, n_partite_sq, giocatori = st, Counter(), {}
        squadre = g.get("T") or []
        abbr = [t.get("t") for t in squadre]
        for i, t in enumerate(squadre):
            sq = t.get("t")
            opp = abbr[1 - i] if len(abbr) == 2 else ""
            casa = 1 if sq == g.get("h") else 0
            gioc, dnp = {}, {}
            for r in t.get("r", []):
                pid, non_gioca, motivo = r[0], r[2], r[3]
                n_righe += 1
                vals = r[4:]
                m = minuti(vals[im]) if len(vals) > im else 0
                if non_gioca:
                    n_dnp += 1
                    motivi[motivo or "(vuoto)"] += 1
                    dnp[pid] = motivo
                    m = 0
                gioc[pid] = m
            # scambi: chi compare nel box di questa squadra ma era di un'altra cambia squadra e riparte
            for pid in gioc:
                s = giocatori.get(pid)
                if s is None:
                    giocatori[pid] = {"team": sq, "mins": deque(maxlen=FINESTRA), "streak": 0, "last_date": "", "last_reason": ""}
                elif s["team"] != sq:
                    s.update(team=sq, mins=deque(maxlen=FINESTRA), streak=0, last_reason="")
            valutata = n_partite_sq[sq] >= MIN_STORIA
            persi, n_ass = 0.0, 0
            if valutata:
                n_valutati += 1
                cand = []
                for pid, s in giocatori.items():
                    if s["team"] == sq and len(s["mins"]) >= MIN_GIOCATE:
                        cand.append((sum(s["mins"]) / len(s["mins"]), pid))
                cand.sort(reverse=True)
                for media, pid in cand[:ROTAZIONE]:
                    if media < MIN_MEDI:
                        break
                    if gioc.get(pid, 0) > 0:
                        continue
                    s = giocatori[pid]
                    mot = dnp.get(pid, "")
                    if mot:
                        s["last_reason"] = mot
                    s["streak"] += 1
                    stato = "DNP" if pid in dnp else ("non_in_box" if pid not in gioc else "0_min")
                    ref = mot or s["last_reason"]
                    n_ass += 1
                    persi += media
                    n_assenze += 1
                    n_lunghe += 1 if s["streak"] > 10 else 0
                    tipi_ct[tipo_motivo(ref)] += 1
                    righe_mese[d[:7]].append([d, g["e"], sq, opp, casa, pid, nomi.get(pid, ""), round(media, 1), stato,
                                              mot, ref, tipo_motivo(ref), s["streak"], s["last_date"]])
                distr[n_ass] += 1
            righe_sq.append([d, g["e"], sq, opp, casa, 1 if valutata else 0, n_ass if valutata else "", round(persi, 1) if valutata else ""])
            # aggiorna la storia
            for pid, m in gioc.items():
                s = giocatori[pid]
                if m > 0:
                    s["mins"].append(m)
                    s["streak"], s["last_date"], s["last_reason"] = 0, d, ""
            n_partite_sq[sq] += 1
    for mese, righe in righe_mese.items():
        with open(os.path.join(OUT, mese + ".csv"), "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["data", "event", "squadra", "avversario", "casa", "pid", "nome", "min_medi", "stato", "motivo_box",
                        "motivo_noto", "tipo_motivo", "partite_consecutive_assente", "ultima_partita_giocata"])
            w.writerows(righe)
    with open(os.path.join(OUT, "partite_squadra.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["data", "event", "squadra", "avversario", "casa", "valutata", "assenti_rotazione", "min_medi_persi"])
        w.writerows(righe_sq)
    with open(os.path.join(OUT, "riepilogo.md"), "w", encoding="utf-8") as fh:
        tot = max(1, n_valutati)
        fh.write("# Assenze dedotte dai box score ESPN (versione 2)\n\n")
        fh.write("Generato: %s UTC\n\n" % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"))
        fh.write("- Partite lette: %d (senza colonna MIN, scartate: %d)\n" % (len(partite), n_senza_label))
        fh.write("- Squadra-partita valutate (>= %d partite di storia nella stagione): %d\n" % (MIN_STORIA, n_valutati))
        fh.write("- Righe giocatore lette: %d, segnate 'non gioca' da ESPN: %d\n" % (n_righe, n_dnp))
        fh.write("- Assenze di rotazione dedotte: %d, di cui oltre 10 partite consecutive: %d\n" % (n_assenze, n_lunghe))
        fh.write("- Rotazione: primi %d per minuti medi, minimo %.0f, ultime %d partite GIOCATE, almeno %d partite con la squadra\n\n" % (ROTAZIONE, MIN_MEDI, FINESTRA, MIN_GIOCATE))
        fh.write("## Squadra-partita per numero di assenti di rotazione\n")
        for k in sorted(distr):
            fh.write("- %d assenti: %d (%.1f%%)\n" % (k, distr[k], 100.0 * distr[k] / tot))
        fh.write("\n## Tipo di motivo (assenze di rotazione; 'ignoto' = ESPN non scrive nulla)\n")
        for k, c in tipi_ct.most_common():
            fh.write("- %s: %d (%.1f%%)\n" % (k, c, 100.0 * c / max(1, n_assenze)))
        fh.write("\n## Motivi scritti da ESPN per chi non gioca (primi 25)\n")
        for mot, c in motivi.most_common(25):
            fh.write("- %s: %d\n" % (mot, c))
    print("Fatto: %d partite, %d assenze dedotte (%d oltre 10 partite). Vedi %s/riepilogo.md" % (len(partite), n_assenze, n_lunghe, OUT))


if __name__ == "__main__":
    main()
