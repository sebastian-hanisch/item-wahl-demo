"""Rätsel als exakte Überdeckung: Sudoku (eigener Erzeuger) und lateinische Quadrate (nur Standardbibliothek).

Items eines Sudokus: erst die 81 Zellen, dann „Ziffer in Zeile“, „Ziffer in Spalte“ und „Ziffer in Block“; durch Vorgaben
erledigte Items und unmögliche Optionen entfallen. Optionen: Zelle für Zelle (zeilenweise), je Zelle Ziffer 1 bis 9.
Die Zellen-Items stehen damit vorn und haben die kleinsten Nummern; `ziffern_zuerst` stellt sie zum Vergleich ans Ende.

Der Erzeuger ist Absicht „aus eigener Hand“: ein zufälliges volles Gitter, dann werden Vorgaben in zufälliger Folge gestrichen,
solange die Lösung eindeutig bleibt (minimales Rätsel). Die Eindeutigkeitsprüfung nutzt selbst die kürzeste Liste. Zufall nur
über SplitMix64 (`itw_rng`)."""

from __future__ import annotations

from dataclasses import dataclass

from itw_core import Problem, build_masks, solve
from itw_instanzen import renumber_items
from itw_rng import SplitMix64


@dataclass(frozen=True)
class Raetsel:
    """Ein Rätsel als Aufgabe; `klassen` teilt die Items in gleichwertige Gruppen (Voraussetzung für das Verzweigen)."""

    problem: Problem
    klassen: dict
    n_zellen: int                 # offene Zellen (= Zahl der Zellen-Items; ihre Nummern stehen in klassen["Zellen"])
    vorgaben: int = 0


KLASSEN_SUDOKU = ("Zellen", "Zeile-Ziffer", "Spalte-Ziffer", "Block-Ziffer")


def sudoku_problem(gitter) -> Raetsel:
    """`gitter`: 81 Zahlen, 0 = leer."""
    if len(gitter) != 81:
        raise ValueError("ein Sudoku hat 81 Zellen")

    def ids(r, c, d):
        return (r * 9 + c, 81 + r * 9 + d, 162 + c * 9 + d, 243 + (r // 3 * 3 + c // 3) * 9 + d)

    erledigt = set()
    for r in range(9):
        for c in range(9):
            if gitter[r * 9 + c]:
                erledigt.update(ids(r, c, gitter[r * 9 + c] - 1))
    behalten = [i for i in range(324) if i not in erledigt]
    nummer = {alt: neu for neu, alt in enumerate(behalten)}
    optionen = []
    for r in range(9):
        for c in range(9):
            if gitter[r * 9 + c]:
                continue
            for d in range(9):
                t = ids(r, c, d)
                if not any(i in erledigt for i in t):
                    optionen.append(tuple(nummer[i] for i in t))
    namen = tuple(_sudoku_name(i) for i in behalten)
    klassen = {name: tuple(nummer[i] for i in behalten if i // 81 == k) for k, name in enumerate(KLASSEN_SUDOKU)}
    problem = Problem(namen, len(namen), tuple(optionen))
    return Raetsel(problem, klassen, len(klassen["Zellen"]), sum(1 for v in gitter if v))


def _sudoku_name(i: int) -> str:
    gruppe, rest = divmod(i, 81)
    a, d = divmod(rest, 9)
    return (f"Zelle {a + 1}/{d + 1}", f"Zeile {a + 1}: {d + 1}", f"Spalte {a + 1}: {d + 1}", f"Block {a + 1}: {d + 1}")[gruppe]


def ziffern_zuerst(raetsel: Raetsel) -> Raetsel:
    """Dasselbe Rätsel mit anderer Nummerierung: erst alle übrigen (Ziffern-)Items, die Zellen zuletzt, je Teil in der alten
    Folge. Die Optionen und ihre Reihenfolge bleiben."""
    zellen = raetsel.klassen["Zellen"]
    folge = [i for i in range(raetsel.problem.n_items) if i not in set(zellen)] + list(zellen)
    neu = {alt: k for k, alt in enumerate(folge)}
    klassen = {name: tuple(neu[i] for i in menge) for name, menge in raetsel.klassen.items()}
    return Raetsel(renumber_items(raetsel.problem, folge), klassen, raetsel.n_zellen, raetsel.vorgaben)


def loesungen_bis(problem: Problem, grenze: int = 2) -> int:
    """Zahl der Lösungen, höchstens `grenze`; Wahl: die erste Liste mit höchstens einer Option, sonst die kürzeste."""
    masks = build_masks(problem)
    ziel = masks.primary
    gefunden = 0

    def rec(active, covered):
        nonlocal gefunden
        if covered & ziel == ziel:
            gefunden += 1
            return
        best, laenge = -1, None
        offen = ziel & ~covered
        while offen:
            low = offen & -offen
            offen ^= low
            i = low.bit_length() - 1
            n = (masks.lists[i] & active).bit_count()
            if laenge is None or n < laenge:
                best, laenge = i, n
                if n <= 1:
                    break
        rest = masks.lists[best] & active
        while rest and gefunden < grenze:
            low = rest & -rest
            rest ^= low
            o = low.bit_length() - 1
            rec(active & ~masks.conflicts[o], covered | masks.covers[o])

    rec(masks.all_options, 0)
    return gefunden


def sudoku_gitter(seed: int) -> list[int]:
    """Ein minimales Rätsel zum Zufalls-Seed `seed` als 81 Zahlen (0 = leer)."""
    rng = SplitMix64(seed)
    leer = sudoku_problem([0] * 81).problem
    folge = list(range(leer.n_options))
    rng.shuffle(folge)
    gemischt = Problem(leer.items, leer.n_primary, tuple(leer.options[o] for o in folge))
    voll = solve(gemischt, first_only=True, store_limit=1).found[0]
    gitter = [0] * 81
    for k in voll:
        o = folge[k]                       # im leeren Sudoku ist Option o = Zelle * 9 + Ziffer
        gitter[o // 9] = o % 9 + 1
    zellen = list(range(81))
    rng.shuffle(zellen)
    for z in zellen:
        alt = gitter[z]
        gitter[z] = 0
        if loesungen_bis(sudoku_problem(gitter).problem) != 1:
            gitter[z] = alt
    return gitter


def sudoku(seed: int) -> Raetsel:
    return sudoku_problem(sudoku_gitter(seed))


# ------------------------------------------------------------------------------------------------------ lateinische Quadrate

def latein_problem(n: int, vorgaben: dict) -> Raetsel:
    """Lateinisches Quadrat der Ordnung n mit Vorgaben {(Zeile, Spalte): Zeichen}. Items: Zellen, Zeile-Zeichen, Spalte-Zeichen."""
    def ids(r, c, s):
        return (r * n + c, n * n + r * n + s, 2 * n * n + c * n + s)

    erledigt = set()
    for (r, c), s in vorgaben.items():
        erledigt.update(ids(r, c, s))
    behalten = [i for i in range(3 * n * n) if i not in erledigt]
    nummer = {alt: neu for neu, alt in enumerate(behalten)}
    optionen = []
    for r in range(n):
        for c in range(n):
            if (r, c) in vorgaben:
                continue
            for s in range(n):
                t = ids(r, c, s)
                if not any(i in erledigt for i in t):
                    optionen.append(tuple(nummer[i] for i in t))
    namen = tuple(f"{('Zelle', 'Zeile', 'Spalte')[i // (n * n)]} {i % (n * n)}" for i in behalten)
    klassen = {name: tuple(nummer[i] for i in behalten if i // (n * n) == k)
               for k, name in enumerate(("Zellen", "Zeile-Zeichen", "Spalte-Zeichen"))}
    return Raetsel(Problem(namen, len(namen), tuple(optionen)), klassen, len(klassen["Zellen"]), len(vorgaben))


def latein_mit_loechern(n: int, loecher: int, seed: int) -> Raetsel:
    """Zufälliges lateinisches Quadrat (erste Lösung bei gemischter Optionsfolge), daraus `loecher` Felder geleert; lösbar,
    aber nicht notwendig eindeutig."""
    rng = SplitMix64(seed)
    leer = latein_problem(n, {}).problem
    folge = list(range(leer.n_options))
    rng.shuffle(folge)
    voll = solve(Problem(leer.items, leer.n_primary, tuple(leer.options[o] for o in folge)), first_only=True,
                 store_limit=1).found[0]
    gitter = {}
    for k in voll:
        o = folge[k]
        gitter[(o // (n * n), (o // n) % n)] = o % n
    zellen = sorted(gitter)
    rng.shuffle(zellen)
    for z in zellen[:loecher]:
        del gitter[z]
    return latein_problem(n, gitter)
