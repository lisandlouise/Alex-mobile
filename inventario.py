#!/usr/bin/env python3
"""Inventario del repository: file per cartella (dimensione, data ultimo commit), workflow e ultima esecuzione.

Scrive data/inventario/inventario.md. Non modifica e non cancella nulla. Solo libreria standard + git + gh.
"""
import collections
import json
import os
import pathlib
import re
import subprocess

OUT = pathlib.Path("data/inventario")
OUT.mkdir(parents=True, exist_ok=True)
L = []


def sh(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=120).stdout
    except Exception:
        return ""


def log(m=""):
    L.append(str(m))


def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return ("%.0f %s" if u == "B" else "%.1f %s") % (n, u)
        n /= 1024.0


files = [f for f in sh("git", "ls-files").split("\n") if f]
size = {}
for f in files:
    try:
        size[f] = os.path.getsize(f)
    except Exception:
        size[f] = 0
log("# Inventario repository")
log("- file tracciati: %d, dimensione totale %s" % (len(files), human(sum(size.values()))))
log("")
log("## Cartelle di primo e secondo livello")
groups = collections.defaultdict(lambda: [0, 0])
for f, s in size.items():
    parts = f.split("/")
    key = "/".join(parts[:2]) if len(parts) > 2 else (parts[0] if len(parts) > 1 else "(radice)")
    groups[key][0] += 1
    groups[key][1] += s
for k, (n, s) in sorted(groups.items()):
    last = "" if k == "(radice)" else sh("git", "log", "-1", "--format=%cs", "--", k).strip()
    log("- %s: %d file, %s, ultimo commit %s" % (k, n, human(s), last or "?"))
log("")
log("## File nella radice")
for f in sorted(f for f in files if "/" not in f):
    log("- %s (%s, ultimo commit %s)" % (f, human(size[f]), sh("git", "log", "-1", "--format=%cs", "--", f).strip()))
log("")
log("## Script (cartelle scripts/, tests/ e file .py/.sh/.js fuori da data)")
for f in sorted(f for f in files if re.search(r"\.(py|sh|js|mjs)$", f) and not f.startswith("data/") and not f.startswith("node_modules")):
    log("- %s (%s, ultimo commit %s)" % (f, human(size[f]), sh("git", "log", "-1", "--format=%cs", "--", f).strip()))
log("")
log("## Workflow e ultima esecuzione")
for f in sorted(x for x in files if x.startswith(".github/workflows/")):
    text = pathlib.Path(f).read_text(encoding="utf-8", errors="replace")
    name = (re.search(r"^name:\s*(.+)$", text, re.M) or [None, "?"])[1].strip()
    trig = [t for t in ("schedule", "workflow_dispatch", "push", "pull_request") if re.search(r"^\s*%s\s*:" % t, text, re.M)]
    runs = sh("gh", "run", "list", "--workflow", os.path.basename(f), "--limit", "1", "--json", "conclusion,createdAt,event")
    try:
        r = json.loads(runs)[0]
        last = "%s (%s, %s)" % (r.get("createdAt", "?")[:16], r.get("event"), r.get("conclusion") or "in corso")
    except Exception:
        last = "nessuna esecuzione"
    log("- %s | nome: %s | attivazioni: %s | ultima: %s | ultimo commit del file %s" % (
        os.path.basename(f), name, ", ".join(trig) or "nessuna", last, sh("git", "log", "-1", "--format=%cs", "--", f).strip()))
log("")
log("## Contenuto di data/ (cartelle e file principali)")
for f in sorted(x for x in files if x.startswith("data/")):
    if size[f] > 200_000 or f.count("/") <= 2:
        log("- %s (%s)" % (f, human(size[f])))
(OUT / "inventario.md").write_text("\n".join(L)[:60000], encoding="utf-8")
print("\n".join(L)[:3000])
