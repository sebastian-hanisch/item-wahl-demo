"""Rechnet die schweren Messreihen vor und friert sie in `itw_messungen.json` ein.

Aufruf:  python tools/itw_make_messungen.py            schreibt die Datei neu
         python tools/itw_make_messungen.py --check    rechnet alles neu und vergleicht mit der Datei (Ausgang 1 bei Abweichung)
         python tools/itw_make_messungen.py --nur leiter sudoku     nur diese Abschnitte (mit --check kombinierbar)

Ein Lauf über alles dauert mehrere Minuten (reines Python, seriell). Alle Werte sind Zählungen oder Verhältnisse und Mediane
von Zählungen, ohne Zeiten; Zufall nur über SplitMix64."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import itw_aufgaben as A  # noqa: E402
import itw_laeufe as L  # noqa: E402
from itw_core import solve  # noqa: E402
from itw_instanzen import pentomino  # noqa: E402
from itw_suche import suche  # noqa: E402
from itw_sudoku import latein_mit_loechern  # noqa: E402

DATEI = ROOT / "itw_messungen.json"

LEITER_AUFGABEN = ("q8", "q9", "q10", "q11", "q12", "p320", "p415", "p512")
DAMEN_ROLLEN = ("EEE", "EAE", "EAA", "AAA")
PENTO_ROLLEN = ("EEE", "EAE", "EEA", "EAA", "AAA")
LATEIN = ((10, 20), (14, 20))
LATEIN_BUDGET = 2_000_000
ZUFALL_AUFGABEN = (("q8", 20, None), ("q10", 20, None), ("p320", 5, L.ZUFALL_BUDGET))
GLEICHSTAND_AUFGABEN = (("q8", 10), ("q10", 10), ("q12", 3), ("p320", 10), ("p415", 3))
FOKUS_PAARE = (("dom22", "m6"), ("dom24", "m6"), ("dom26", "m6"), ("dom28", "m6"), ("dom210", "m6"), ("q6", "m6"),
               ("q8", "m4"), ("dom44", "dom44"), ("q6", "q6"), ("q8", "dom26"), ("dom45", "q6"))
# Weitere Summen, an denen nur kürzeste Liste gegen die beiden Blockreihenfolgen verglichen wird
FOKUS_WEITERE = (("m4", "m4"), ("m6", "m6"), ("q7", "q7"), ("q8", "q6"), ("dom44", "m6"))


def sag(text, t0):
    print(f"  {text}  [{time.time() - t0:.0f} s]", flush=True)


def abschnitt_leiter(t0):
    out = {}
    for key in LEITER_AUFGABEN:
        out[key] = L.leiter(A.aufgabe(key).problem)
        sag(f"Leiter {key}", t0)
    out["p610"] = L.enden(A.aufgabe("p610").problem)
    sag("Enden p610", t0)
    return out


def abschnitt_sudoku(t0):
    out = {str(seed): L.sudoku_eintrag(seed) for seed in L.SUDOKU_SEEDS}
    sag("40 Sudokus", t0)
    return out


def abschnitt_sudoku_ziffern_zuerst(t0):
    """Dieselben 40 Rätsel mit den Ziffern-Items zuerst und den Zellen zuletzt."""
    out = {str(seed): L.sudoku_eintrag(seed, ziffern_vorn=True) for seed in L.SUDOKU_SEEDS}
    sag("40 Sudokus, Ziffern zuerst", t0)
    return out


def abschnitt_rollen(t0):
    out = {}
    for key in ("q8", "q9", "q10", "q11", "q12"):
        puzzle = A.aufgabe(key)
        out[key] = L.rollen_tabelle(puzzle.problem, L.enge_menge(key, puzzle), DAMEN_ROLLEN)
        sag(f"Rollen {key}", t0)
    for key in ("p320", "p320g", "p415", "p415g"):
        puzzle = A.aufgabe(key)
        out[key] = L.rollen_tabelle(puzzle.problem, L.enge_menge(key, puzzle), PENTO_ROLLEN)
        out[key]["optionen"] = puzzle.problem.n_options
        sag(f"Rollen {key}", t0)
    return out


def abschnitt_nur_teile(t0):
    """Verzweigen (und prüfen) nur über die zwölf Teile; mit Budget."""
    out = {}
    for key in ("p320", "p415", "p320g"):
        puzzle = A.aufgabe(key)
        teile = tuple(range(len(puzzle.cells), puzzle.problem.n_primary))
        r = solve(puzzle.problem, branch_items=teile, node_budget=L.GROSSES_BUDGET)
        out[key] = {"knoten": r.nodes, "loesungen": r.solutions, "abbruch": r.aborted}
        sag(f"nur Teile {key}", t0)
    return out


def abschnitt_latein(t0):
    """Lateinische Quadrate mit 60 % Löchern, erste Lösung; E = Zellen."""
    out = {}
    for n, anzahl in LATEIN:
        werte = {"ZZZ": [], "ZAA": [], "AAA": []}
        for seed in range(1, anzahl + 1):
            r = latein_mit_loechern(n, int(0.6 * n * n), seed)
            zellen = tuple(range(r.n_zellen))
            # ZZZ ist dasselbe wie die kürzeste Liste nur über die Zellen: schnell mit itw_core.solve
            eng = solve(r.problem, branch_items=zellen, first_only=True, node_budget=LATEIN_BUDGET)
            werte["ZZZ"].append({"knoten": eng.nodes, "abbruch": eng.aborted})
            for name, kombi in (("ZAA", "EAA"), ("AAA", "AAA")):
                lauf = suche(r.problem, L.rollen_fuer(r.problem, zellen, kombi), first_only=True, node_budget=LATEIN_BUDGET)
                werte[name].append({"knoten": lauf.nodes, "abbruch": lauf.aborted})
        out[str(n)] = {name: {"median": median(x["knoten"] for x in v), "max": max(x["knoten"] for x in v),
                              "abbrueche": sum(x["abbruch"] for x in v), "anzahl": anzahl} for name, v in werte.items()}
        sag(f"lateinische Quadrate n = {n}", t0)
    return out


def abschnitt_zufall(t0):
    out = {}
    for key, anzahl, budget in ZUFALL_AUFGABEN:
        problem = A.aufgabe(key).problem
        eintrag = {"budget": budget}
        for name, pruefen in (("ohne", False), ("mit", True)):
            laeufe = [L.zufall_lauf(problem, pruefen, seed, budget) for seed in range(1, anzahl + 1)]
            eintrag[name] = {"knoten": [x["knoten"] for x in laeufe], "abbrueche": sum(x["abbruch"] for x in laeufe),
                             "loesungen": sorted({x["loesungen"] for x in laeufe if not x["abbruch"]})}
            sag(f"zufälliges Item {key} {name}", t0)
        eintrag["kleinste"] = solve(problem).nodes
        out[key] = eintrag
    return out


def abschnitt_gleichstand(t0):
    out = {}
    for key, anzahl in GLEICHSTAND_AUFGABEN:
        problem = A.aufgabe(key).problem
        eintrag = {"klein": L.gleichstand_lauf(problem, "klein"), "gross": L.gleichstand_lauf(problem, "gross"),
                   "zufall": [L.gleichstand_lauf(problem, "zufall", s) for s in range(1, anzahl + 1)],
                   # Gegenprobe zu einer früheren Rechnung: unter mehreren Einer-Listen immer die kleinste Nummer
                   "gross_einer_klein": L.gleichstand_lauf(problem, "gross", einer_gleichstand="klein")}
        out[key] = eintrag
        sag(f"Gleichstand {key}", t0)
    verhaeltnisse = []
    for seed in L.SUDOKU_SEEDS:
        problem = L.sudoku(seed).problem
        verhaeltnisse.append(L.gleichstand_lauf(problem, "gross") / L.gleichstand_lauf(problem, "klein"))
    out["sudoku"] = {"median": median(verhaeltnisse), "min": min(verhaeltnisse), "max": max(verhaeltnisse),
                     "anzahl": len(verhaeltnisse)}
    sag("Gleichstand Sudoku", t0)
    return out


def abschnitt_reihenfolge(t0):
    """3×20, feste Folge und kürzeste Liste in beiden Nummerierungen, V in einer Lage und V frei."""
    out = {}
    for fix_v, v_name in ((True, "v_fest"), (False, "v_frei")):
        for nummerierung, seite in (("columns", "kurz"), ("rows", "lang")):
            problem = pentomino(3, 20, fix_v=fix_v, numbering=nummerierung).problem
            for stufe, regel in (("fest", "first"), ("kleinste", "smallest")):
                r = solve(problem, rule=regel, node_budget=L.GROSSES_BUDGET)
                out[f"{v_name} {seite} {stufe}"] = {"knoten": r.nodes, "loesungen": r.solutions, "abbruch": r.aborted}
                sag(f"3x20 {v_name} {seite} {stufe}", t0)
    return out


def abschnitt_kosten(t0):
    out = {}
    for key in ("q8", "q10", "p320"):
        out[key] = L.kosten_eintrag(A.aufgabe(key).problem)
        sag(f"Kosten {key}", t0)
    out["sudoku"] = L.kosten_sudoku()
    sag("Kosten Sudoku", t0)
    return out


def abschnitt_fokus(t0):
    out = {"paare": {}, "weitere": {}, "sudoku_paare": []}
    for a, b in FOKUS_PAARE:
        out["paare"][f"{a} {b}"] = L.fokus(a, b)
        sag(f"zwei Aufgaben {a} + {b}", t0)
    for a, b in FOKUS_WEITERE:
        e = L.fokus(a, b)
        out["weitere"][f"{a} {b}"] = e
        sag(f"zwei Aufgaben {a} + {b}", t0)
    from itw_summe import blockweise, summe
    for s in range(1, 21):
        a, b = L.sudoku(s).problem, L.sudoku(s + 20).problem
        ab, ia, ib = summe(a, b)
        out["sudoku_paare"].append({"knoten": solve(ab).nodes, "ab": blockweise(ab, [ia, ib]).nodes,
                                    "ba": blockweise(ab, [ib, ia]).nodes})
    sag("20 Sudoku-Paare", t0)
    return out


def abschnitt_springen(t0):
    out = []
    for familie in L.SPRING_FAMILIEN:
        e = L.spring_familie(familie)
        e["familie"] = list(familie)
        out.append(e)
        sag(f"Zufallssummen {familie}", t0)
    return out


ABSCHNITTE = {
    "leiter": abschnitt_leiter, "sudoku": abschnitt_sudoku, "rollen": abschnitt_rollen, "nur_teile": abschnitt_nur_teile,
    "latein": abschnitt_latein, "zufall": abschnitt_zufall, "gleichstand": abschnitt_gleichstand,
    "reihenfolge": abschnitt_reihenfolge, "kosten": abschnitt_kosten, "fokus": abschnitt_fokus,
    "springen": abschnitt_springen, "sudoku_ziffern_zuerst": abschnitt_sudoku_ziffern_zuerst,
}


def schreibe(daten):
    DATEI.write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def vergleiche(alt, neu, pfad=""):
    """Unterschiede als Liste; Gleitkommazahlen mit relativer Toleranz 1e-9."""
    if isinstance(alt, dict) and isinstance(neu, dict):
        fehler = [f"{pfad}: Schlüssel {sorted(set(alt) ^ set(neu))}"] if set(alt) != set(neu) else []
        for k in set(alt) & set(neu):
            fehler += vergleiche(alt[k], neu[k], f"{pfad}/{k}")
        return fehler
    if isinstance(alt, list) and isinstance(neu, list):
        if len(alt) != len(neu):
            return [f"{pfad}: Länge {len(alt)} gegen {len(neu)}"]
        return [f for k, (x, y) in enumerate(zip(alt, neu)) for f in vergleiche(x, y, f"{pfad}/{k}")]
    if isinstance(alt, float) or isinstance(neu, float):
        gleich = alt is not None and neu is not None and abs(alt - neu) <= 1e-9 * max(1.0, abs(alt))
        return [] if gleich else [f"{pfad}: {alt} gegen {neu}"]
    return [] if alt == neu else [f"{pfad}: {alt} gegen {neu}"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--nur", nargs="+", choices=list(ABSCHNITTE))
    args = parser.parse_args()
    namen = args.nur or list(ABSCHNITTE)
    daten = json.loads(DATEI.read_text(encoding="utf-8")) if DATEI.exists() else {}
    t0 = time.time()
    fehler = []
    for name in namen:
        print(f"== {name}", flush=True)
        neu = json.loads(json.dumps(ABSCHNITTE[name](t0)))
        if args.check:
            hier = [f"{name}: fehlt in der Datei"] if name not in daten else vergleiche(daten[name], neu, name)
            fehler += hier
            print(f"Abschnitt {name}: {len(hier)} Abweichungen", flush=True)
        else:
            daten[name] = neu
            schreibe(daten)
    if args.check:
        for f in fehler[:40]:
            print("ABWEICHUNG", f)
        print(f"--check: {len(fehler)} Abweichungen in {len(namen)} Abschnitten ({time.time() - t0:.0f} s)")
        return 1 if fehler else 0
    print(f"geschrieben: {DATEI.name} ({time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
