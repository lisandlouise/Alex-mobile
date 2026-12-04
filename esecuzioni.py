#!/usr/bin/env python3
"""Calendario reale delle esecuzioni dei workflow di raccolta: quante partenze schedulate GitHub ha davvero fatto.
Scrive data/inventario/esecuzioni.md (riepilogo in testa). Solo lettura (gh). Esce sempre con 0."""
import collections, datetime, json, os, pathlib, statistics, subprocess, traceback

OUT = pathlib.Path("data/inventario/esecuzioni.md")
WF = [("collect-diretta-nba.yml", "Diretta quote"), ("collect-pinnapi.yml", "Pinnacle"), ("collect-espn.yml", "ESPN")]
L = []


def log(m=""):
    print(m, flush=True); L.append(m)


def runs(wf):
    try:
        out = subprocess.run(["gh", "run", "list", "--workflow", wf, "--limit", "200", "--json", "createdAt,startedAt,updatedAt,event,conclusion,status"],
                             capture_output=True, text=True, timeout=120).stdout
        return json.loads(out)
    except Exception:
        return []


def t(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    log("# Esecuzioni reali dei workflow - %s UTC" % now.strftime("%Y-%m-%d %H:%M"))
    for wf, label in WF:
        rs = runs(wf)
        sch = sorted([r for r in rs if r.get("event") == "schedule"], key=lambda r: r["createdAt"])
        log("")
        log("## %s (%s)" % (label, wf))
        if not rs:
            log("- nessuna esecuzione trovata")
            continue
        last24 = [r for r in sch if now - t(r["createdAt"]) <= datetime.timedelta(hours=24)]
        log("- esecuzioni totali lette: %d; schedulate: %d; manuali: %d" % (len(rs), len(sch), sum(1 for r in rs if r.get("event") == "workflow_dispatch")))
        log("- schedulate nelle ultime 24 ore: %d" % len(last24))
        if len(sch) >= 2:
            gaps = [(t(b["createdAt"]) - t(a["createdAt"])).total_seconds() / 60.0 for a, b in zip(sch, sch[1:])]
            log("- minuti tra una partenza schedulata e la successiva: mediana %.0f, massimo %.0f" % (statistics.median(gaps), max(gaps)))
        log("- esiti schedulate: %s" % dict(collections.Counter(r.get("conclusion") or r.get("status") for r in sch)))
        byh = collections.Counter(t(r["createdAt"]).strftime("%H") for r in last24)
        log("- partenze per ora UTC nelle ultime 24 ore: %s" % " ".join("%s:%d" % (h, byh[h]) for h in sorted(byh)))
        log("- ultime 12 schedulate (UTC, esito, minuti di durata):")
        for r in sch[-12:]:
            try:
                dur = (t(r["updatedAt"]) - t(r["startedAt"])).total_seconds() / 60.0
            except Exception:
                dur = -1
            log("  %s %s %.0f" % (r["createdAt"][:16], r.get("conclusion") or r.get("status"), dur))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("\n".join(L) + "\nERRORE:\n" + traceback.format_exc(), encoding="utf-8")
