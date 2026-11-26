"""Die Läufe, die App, Tests und `tools/itw_make_messungen.py` gemeinsam benutzen: Leiter, Rollen, Gleichstand und Zufall,
Kosten, zwei Aufgaben in einer. Jede Funktion rechnet aus den Einheiten und gibt nur Zählwerte zurück."""

from __future__ import annotations

from statistics import median

import itw_aufgaben as A
from itw_core import Problem, item_mask, solve
from itw_dlx import VARIANTEN, break_even, messe
from itw_suche import STUFEN, leiter_lauf, suche
from itw_summe import blockformel, blockweise, summe
from itw_sudoku import sudoku, ziffern_zuerst
from itw_wahl import Rollen

SUDOKU_SEEDS = tuple(range(1, 41))
SUDOKU_BUDGET = 100_000           # Knotenbudget der Leiter beim Sudoku (die feste Folge bricht dort oft ab)
GROSSES_BUDGET = 20_000_000       # Abbruchgrenze der ungünstigen festen Folgen
ZUFALL_BUDGET = 1_000_000         # zufälliges Item am 3×20
ROLLEN_KOMBIS = tuple(a + b + c for a in "EA" for b in "EA" for c in "EA")  # E = enge Menge, A = alle (verzweigen, leer, Einer)


def lauf_dict(r) -> dict:
    return {"knoten": r.nodes, "gelesen": r.gelesen, "loesungen": r.solutions, "abbruch": r.aborted}


# --------------------------------------------------------------------------------------------------------------- Leiter

def leiter(problem: Problem, budget: int | None = None) -> dict:
    """Alle vier Stufen: Knoten, gelesene Längen, Lösungen, Abbruch."""
    return {stufe: lauf_dict(leiter_lauf(problem, stufe, node_budget=budget)) for stufe in STUFEN}


def enden(problem: Problem, budget: int | None = None) -> dict:
    """Nur die beiden Enden der Leiter (feste Folge und kleinste Liste), mit `itw_core.solve` (ohne gelesene Längen)."""
    out = {}
    for stufe, regel in (("fest", "first"), ("kleinste", "smallest")):
        r = solve(problem, rule=regel, node_budget=budget)
        out[stufe] = {"knoten": r.nodes, "gelesen": None, "loesungen": r.solutions, "abbruch": r.aborted}
    return out


def sudoku_eintrag(seed: int, ziffern_vorn: bool = False) -> dict:
    """Ein Rätsel: Größen, Leiter (Budget) und alle acht Rollenbelegungen mit enger Menge = Zellen. Ohne `ziffern_vorn`
    sind die Zellen zuerst nummeriert, mit `ziffern_vorn` die Ziffern-Items (Zellen zuletzt)."""
    r = sudoku(seed)
    if ziffern_vorn:
        r = ziffern_zuerst(r)
    zellen = r.klassen["Zellen"]
    return {"vorgaben": r.vorgaben, "zellen": r.n_zellen, "leiter": leiter(r.problem, SUDOKU_BUDGET),
            "rollen": rollen_tabelle(r.problem, zellen, ROLLEN_KOMBIS)}


# --------------------------------------------------------------------------------------------------------------- Rollen

def rollen_fuer(problem: Problem, eng, kombi: str) -> Rollen:
    """`kombi`: drei Zeichen E (enge Menge `eng`) oder A (alle primären Items) für verzweigen, leer prüfen, Einer."""
    if len(kombi) != 3 or set(kombi) - set("EA"):
        raise ValueError(f"unbekannte Kombination {kombi}")
    alle = (1 << problem.n_primary) - 1
    maske = {"E": item_mask(eng), "A": alle}
    return Rollen(maske[kombi[0]], maske[kombi[1]], maske[kombi[2]])


def rollen_lauf(problem: Problem, eng, kombi: str, budget: int | None = None) -> dict:
    return lauf_dict(suche(problem, rollen_fuer(problem, eng, kombi), "kleinste", node_budget=budget))


def rollen_tabelle(problem: Problem, eng, kombis, budget: int | None = None) -> dict:
    return {k: rollen_lauf(problem, eng, k, budget) for k in kombis}


def enge_menge(key: str, puzzle) -> tuple[int, ...]:
    """Die enge Menge je Familie: Damen die Reihen, Pentomino die Felder (Sudoku: die Zellen, siehe `sudoku`)."""
    if puzzle.kind == "queens":
        return tuple(range(puzzle.rows))
    if puzzle.kind == "polyomino":
        return tuple(range(len(puzzle.cells)))
    raise ValueError(f"keine enge Menge für {key}")


# ------------------------------------------------------------------------------------------- Gleichstand und Zufall

def gleichstand_lauf(problem: Problem, gleichstand: str, seed: int = 0, einer_gleichstand: str | None = None) -> int:
    return suche(problem, None, "kleinste", gleichstand, seed=seed, einer_gleichstand=einer_gleichstand).nodes


def zufall_lauf(problem: Problem, pruefen: bool, seed: int, budget: int | None = None) -> dict:
    """Zufälliges offenes Item, ohne Prüfungen oder mit Leer- und Einer-Prüfung (Einer: kleinste Nummer)."""
    alle = (1 << problem.n_primary) - 1
    rollen = Rollen(alle, alle if pruefen else 0, alle if pruefen else 0)
    r = suche(problem, rollen, "zufall", seed=seed, node_budget=budget, einer_gleichstand="klein")
    return {"knoten": r.nodes, "abbruch": r.aborted, "loesungen": r.solutions}


# --------------------------------------------------------------------------------------------------------------- Kosten

def kosten_eintrag(problem: Problem, budget: int | None = None) -> dict:
    return {v: messe(problem, v, budget) for v in VARIANTEN}


def kosten_sudoku(seeds=SUDOKU_SEEDS, budget: int = SUDOKU_BUDGET) -> dict:
    """Summen und Mediane über die Rätsel je Variante (die feste Folge mit Knotenbudget; ihre Zahlen sind Untergrenzen)."""
    je = {v: [] for v in VARIANTEN}
    for seed in seeds:
        problem = sudoku(seed).problem
        for v in VARIANTEN:
            je[v].append(messe(problem, v, budget))
    out = {}
    for v, laeufe in je.items():
        out[v] = {f: sum(x[f] for x in laeufe) for f in ("knoten", "updates", "gelesen")}
        out[v]["abbrueche"] = sum(x["abbruch"] for x in laeufe)
        out[v].update({f"median_{f}": median(x[f] for x in laeufe) for f in ("knoten", "updates", "gelesen")})
    paare = list(zip(je["ab1"], je["kleinste"]))
    out["ab1_gegen_kleinste"] = {"knoten": median(a["knoten"] / b["knoten"] for a, b in paare),
                                 "gelesen": median(a["gelesen"] / b["gelesen"] for a, b in paare)}
    return out


def c_stern(werte: dict, variante: str) -> float | None:
    """c* einer Variante gegen die feste Folge derselben Aufgabe (None, wenn die feste Folge abgebrochen wurde)."""
    fest = werte["fest"]
    if fest.get("abbruch") or fest.get("abbrueche"):
        return None
    return break_even(fest["updates"], werte[variante]["updates"], werte[variante]["gelesen"])


# ------------------------------------------------------------------------------------------------- zwei Aufgaben in einer

def teil_allein(key: str) -> dict:
    r = solve(A.aufgabe(key).problem)
    return {"knoten": r.nodes, "loesungen": r.solutions}


def fokus(key_a: str, key_b: str, budget: int = 5_000_000) -> dict:
    """Alle sechs Läufe zu zwei Teilen: kürzeste Liste (A bzw. B zuerst nummeriert), blockweise (A dann B bzw. B dann A,
    beide mit A zuerst nummeriert), feste Folge (A bzw. B zuerst nummeriert)."""
    a, b = A.aufgabe(key_a).problem, A.aufgabe(key_b).problem
    ab, ia, ib = summe(a, b)
    ba, _, _ = summe(b, a)

    def eintrag(r):
        return {"knoten": r.nodes, "loesungen": r.solutions, "abbruch": r.aborted}

    laeufe = {
        ("kleinste", "A"): eintrag(solve(ab, node_budget=budget)),
        ("kleinste", "B"): eintrag(solve(ba, node_budget=budget)),
        ("blockweise", "A"): eintrag(blockweise(ab, [ia, ib], budget)),
        ("blockweise", "B"): eintrag(blockweise(ab, [ib, ia], budget)),
        ("fest", "A"): eintrag(solve(ab, rule="first", node_budget=budget)),
        ("fest", "B"): eintrag(solve(ba, rule="first", node_budget=budget)),
    }
    allein_a, allein_b = teil_allein(key_a), teil_allein(key_b)
    formel = {"A": blockformel(allein_a["knoten"], allein_a["loesungen"], allein_b["knoten"]),
              "B": blockformel(allein_b["knoten"], allein_b["loesungen"], allein_a["knoten"])}
    return {"a": allein_a, "b": allein_b, "laeufe": {f"{regel} {zuerst}": v for (regel, zuerst), v in laeufe.items()},
            "formel": formel}


def springen_klasse(knoten: int, ab: int, ba: int) -> str:
    """Wo liegt die kürzeste Liste gegen die beiden Blockreihenfolgen? "eine" (genau eine davon), "unter", "zwischen", "ueber"."""
    if knoten in (ab, ba):
        return "eine"
    if knoten < min(ab, ba):
        return "unter"
    if knoten > max(ab, ba):
        return "ueber"
    return "zwischen"


# Zufallssummen: (Items je Teil, Optionsgröße, Optionen je Teil, Zahl der Summen)
SPRING_FAMILIEN = ((8, 2, 10, 1000), (12, 3, 18, 1000), (12, 2, 20, 1000), (18, 3, 30, 1000), (24, 3, 60, 1000), (30, 3, 90, 500))


def spring_summe(familie, s: int, budget: int = 2_000_000) -> dict:
    """Die Summe Nummer s (ab 1) einer Familie: Teile aus den Zufalls-Seeds 2s und 2s + 1."""
    items, groesse, optionen, _ = familie
    a = A.zufalls_aufgabe(items, groesse, optionen, 2 * s)
    b = A.zufalls_aufgabe(items, groesse, optionen, 2 * s + 1)
    ab, ia, ib = summe(a, b)
    k = solve(ab, node_budget=budget)
    x = blockweise(ab, [ia, ib], budget)
    y = blockweise(ab, [ib, ia], budget)
    abbruch = k.aborted or x.aborted or y.aborted
    return {"knoten": k.nodes, "ab": x.nodes, "ba": y.nodes, "abbruch": abbruch,
            "klasse": None if abbruch else springen_klasse(k.nodes, x.nodes, y.nodes),
            "loesungen_gleich": abbruch or k.solutions == x.solutions == y.solutions}


def spring_familie(familie, budget: int = 2_000_000) -> dict:
    zaehler = {"summen": 0, "eine": 0, "unter": 0, "zwischen": 0, "ueber": 0}
    zur_schlechteren, zur_besseren = 1.0, 1.0
    for s in range(1, familie[3] + 1):
        e = spring_summe(familie, s, budget)
        if e["abbruch"]:
            continue
        if not e["loesungen_gleich"]:
            raise AssertionError("verschiedene Lösungszahlen")
        zaehler["summen"] += 1
        zaehler[e["klasse"]] += 1
        zur_schlechteren = max(zur_schlechteren, e["knoten"] / max(e["ab"], e["ba"]))
        zur_besseren = max(zur_besseren, e["knoten"] / min(e["ab"], e["ba"]))
    zaehler["max_zur_schlechteren"] = zur_schlechteren
    zaehler["max_zur_besseren"] = zur_besseren
    return zaehler
