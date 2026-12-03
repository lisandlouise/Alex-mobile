#!/usr/bin/env python3
"""Pulizia guidata del repository: cancella solo i percorsi indicati, mai quelli protetti.

Uso: python pulizia.py --paths "percorso1,percorso2" --apply 0|1
Senza --apply 1 mostra solo cosa verrebbe cancellato (prova a vuoto). Scrive data/inventario/pulizia.md.
"""
import argparse
import pathlib
import shutil
import subprocess

PROTETTI = [
    "data/diretta_nba", "data/oddspapi", "data/pinnapi",
    "scripts/collect_diretta_nba.py", ".github/workflows/collect-diretta-nba.yml",
    ".github/workflows/oddspapi-storico.yml", ".github/workflows/collect-pinnapi.yml",
    "oddspapi_storico.py", "collect_pinnapi.py",
    "README.md",
]


def protetto(p):
    p = p.strip("/")
    if not p or p in (".", "..", ".git", ".github", ".github/workflows") or p.startswith(".git/"):
        return True
    return any(p == q or p.startswith(q + "/") for q in PROTETTI)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", default="")
    ap.add_argument("--apply", default="0")
    a = ap.parse_args()
    apply = a.apply == "1"
    out = ["# Pulizia - %s" % ("CANCELLAZIONE" if apply else "PROVA A VUOTO (non cancella nulla)")]
    tracked = set(subprocess.run(["git", "ls-files"], capture_output=True, text=True).stdout.split("\n"))
    for raw in [x.strip() for x in a.paths.split(",") if x.strip()]:
        p = raw.strip("/")
        path = pathlib.Path(p)
        n = len([f for f in tracked if f == p or f.startswith(p + "/")])
        if ".." in p.split("/") or p.startswith("/"):
            out.append("- RIFIUTATO (percorso non valido): %s" % raw)
        elif protetto(p):
            out.append("- RIFIUTATO (protetto): %s" % p)
        elif not path.exists():
            out.append("- non trovato: %s" % p)
        else:
            out.append("- %s: %s (%d file tracciati)" % ("CANCELLATO" if apply else "da cancellare", p, n))
            if apply:
                shutil.rmtree(path) if path.is_dir() else path.unlink()
    out.append("")
    pathlib.Path("data/inventario").mkdir(parents=True, exist_ok=True)
    pathlib.Path("data/inventario/pulizia.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
