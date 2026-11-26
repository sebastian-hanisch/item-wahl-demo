"""Aufgaben der Demo: Handmatrix, Ring und Dreieck, n Damen, Dominobretter, Pentomino (auch mit gestrichenen Optionen),
Zufallsaufgaben. Pflasterungen und Damen baut `itw_instanzen` (Kopie aus der Einstiegsdemo), die Rätsel `itw_sudoku`.

Nummerierung, an der alle Knotenzahlen hängen: Pentomino: Felder spaltenweise (kurze Seite zuerst) oder zeilenweise
(lange Seite zuerst), danach die zwölf Teile alphabetisch; das V-Teil bekommt nur seine erste Lage. n Damen: erst die Reihen,
dann die Spalten (primär), die Diagonalen sekundär. Domino: Felder spaltenweise, je Feld erst der Stein nach unten, dann nach rechts."""

from __future__ import annotations

from itw_core import Problem, make_problem
from itw_instanzen import Puzzle, domino, pentomino, queens
from itw_rng import SplitMix64

# --------------------------------------------------------------------------------------------------- kleine Handaufgaben

# Die Handmatrix dieser Demo (eine andere als in der Einstiegsdemo): sechs Items a bis f, acht Optionen.
HAND_OPTIONS = ("abd", "ace", "ad", "bc", "bd", "bdf", "cd", "def")


def handmatrix() -> Puzzle:
    return Puzzle(make_problem(tuple("abcdef"), (), tuple(tuple(o) for o in HAND_OPTIONS)), "matrix")


def ring() -> Puzzle:
    """Vier Items im Ring mit den Optionen ab, ac, bd, cd: zwei Lösungen."""
    return Puzzle(make_problem(tuple("abcd"), (), (("a", "b"), ("a", "c"), ("b", "d"), ("c", "d"))), "matrix")


def dreieck() -> Puzzle:
    """Drei Items mit den Optionen ef, eg, fg: keine Lösung."""
    return Puzzle(make_problem(tuple("efg"), (), (("e", "f"), ("e", "g"), ("f", "g"))), "matrix")


def verstuemmeltes_brett(n: int) -> Puzzle:
    """n × n ohne die zwei gegenüberliegenden Ecken: keine Dominopflasterung."""
    return domino(n, n, removed=((0, 0), (n - 1, n - 1)))


# ------------------------------------------------------------------------------------------------------ Pentomino-Modelle

def gebiete_ok(platz, rows: int, cols: int, groesse: int = 5) -> bool:
    """Hat nach dem Legen auf `platz` jedes zusammenhängende freie Gebiet ein Vielfaches von `groesse` Feldern?"""
    frei = {(r, c) for r in range(rows) for c in range(cols)} - set(platz)
    while frei:
        stapel = [frei.pop()]
        zahl = 0
        while stapel:
            r, c = stapel.pop()
            zahl += 1
            for nachbar in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if nachbar in frei:
                    frei.remove(nachbar)
                    stapel.append(nachbar)
        if zahl % groesse:
            return False
    return True


def gestrichen(puzzle: Puzzle) -> Puzzle:
    """Dieselbe Pentomino-Aufgabe ohne die Optionen, die ein freies Gebiet hinterlassen, das nicht in Fünfer aufgeht
    (eine solche Option kommt in keiner Lösung vor)."""
    problem = puzzle.problem
    behalten = tuple(option for o, option in enumerate(problem.options)
                     if gebiete_ok(puzzle.option_cells(o), puzzle.rows, puzzle.cols))
    return Puzzle(Problem(problem.items, problem.n_primary, behalten), puzzle.kind, puzzle.rows, puzzle.cols, puzzle.cells,
                  puzzle.pieces)


PENTO_MASSE = {"p320": (3, 20), "p415": (4, 15), "p512": (5, 12), "p610": (6, 10)}


# ----------------------------------------------------------------------------------------------------------- Aufgabenschlüssel

def aufgabe(key: str) -> Puzzle:
    """Aufgabe nach Schlüssel: hand, ring, dreieck, q<n>, dom<rr><cc> (zwei Ziffernstellen für die Spalten), m<n>,
    p320 / p415 / p512 / p610 (V in einer Lage), mit angehängtem "g" mit gestrichenen Optionen, "z" zeilenweise nummeriert."""
    if key == "hand":
        return handmatrix()
    if key == "ring":
        return ring()
    if key == "dreieck":
        return dreieck()
    if key.startswith("q"):
        return queens(int(key[1:]))
    if key.startswith("dom"):
        return domino(int(key[3]), int(key[4:]))
    if key.startswith("m"):
        return verstuemmeltes_brett(int(key[1:]))
    rows, cols = PENTO_MASSE[key[:4]]
    zeilenweise = "z" in key[4:]
    puzzle = pentomino(rows, cols, numbering="rows" if zeilenweise else "columns")
    return gestrichen(puzzle) if "g" in key[4:] else puzzle


def klassen_fuer(key: str, puzzle: Puzzle) -> dict:
    """Die gleichwertigen Item-Klassen einer Aufgabe (für die Voraussetzung beim Verzweigen); leer: keine bekannt."""
    problem = puzzle.problem
    if puzzle.kind == "queens":
        n = puzzle.rows
        return {"Reihen": tuple(range(n)), "Spalten": tuple(range(n, 2 * n))}
    if puzzle.kind == "polyomino":
        felder = len(puzzle.cells)
        return {"Felder": tuple(range(felder)), "Teile": tuple(range(felder, problem.n_primary))}
    return {}


# -------------------------------------------------------------------------------------------------------- Zufallsaufgaben

def zufalls_aufgabe(n_items: int, groesse: int, n_optionen: int, seed: int) -> Problem:
    """Zufällige Optionen gleicher Größe mit einer eingepflanzten Lösung (`n_items` durch `groesse` teilbar)."""
    rng = SplitMix64(seed)
    reihenfolge = list(range(n_items))
    rng.shuffle(reihenfolge)
    optionen = {tuple(sorted(reihenfolge[i:i + groesse])) for i in range(0, n_items, groesse)}
    while len(optionen) < n_optionen:
        menge = set()
        while len(menge) < groesse:
            menge.add(rng.below(n_items))
        optionen.add(tuple(sorted(menge)))
    liste = sorted(optionen)
    rng.shuffle(liste)
    return Problem(tuple(f"i{i}" for i in range(n_items)), n_items, tuple(liste))
