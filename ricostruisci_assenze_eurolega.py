#!/usr/bin/env python3
"""Assenze di rotazione Eurolega, con lo STESSO metodo dell'NBA (ricostruisci_assenze.py, versione 3).

Legge data/eurolega_api/box/*.jsonl (tabellini dell'API ufficiale, scritti da scripts/collect_euroleague_api.py nello stesso
formato dei box ESPN) e scrive in data/eurolega_api/assenze/: AAAA-MM.csv, partite_squadra.csv, riepilogo.md.

Differenze rispetto all'NBA (solo parametri, il codice e' lo stesso):
  - rotazione: primi 8 per minuti medi, minimo 12 minuti medi (le partite durano 40 minuti, non 48)
  - nessun filtro 'squadre NBA'
  - la storia di ogni giocatore contiene SOLO le partite di Eurolega: chi manca in campionato ma gioca in Eurolega non risulta assente
    e chi gioca in campionato ma salta l'Eurolega risulta assente (si vede dai suoi minuti: 0 in Eurolega)
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ricostruisci_assenze as A

ROOT = os.environ.get("EL_API_DIR", "data/eurolega_api")
A.ROOT = ROOT
A.OUT = os.path.join(ROOT, "assenze")
A.ROTAZIONE, A.MIN_MEDI = 8, 12.0
A.filtra_nba = lambda partite: (partite, 0)

if __name__ == "__main__":
    A.main()
    p = os.path.join(A.OUT, "riepilogo.md")
    try:
        t = open(p, encoding="utf-8").read()
        t = t.replace("# Assenze dedotte dai box score ESPN (versione 3)", "# Assenze di rotazione Eurolega dedotte dai tabellini dell'API ufficiale (metodo NBA versione 3, rotazione 8, minimo 12 minuti)", 1)
        t = t.replace("squadre non NBA (amichevoli estere, All-Star)", "squadre non riconosciute (non usato per l'Eurolega)")
        open(p, "w", encoding="utf-8").write(t)
    except OSError:
        pass
