"""Gemeinsame Fixtures und zweite, unabhängige Rechenwege auf Python-Mengen (nur für die Tests).

Die Mini-Instanz ist die Handmatrix dieser Demo (DEMO-PLAYBOOK §1b): Items a bis f, Optionen O1 = {a,b,d}, O2 = {a,c,e},
O3 = {a,d}, O4 = {b,c}, O5 = {b,d}, O6 = {b,d,f}, O7 = {c,d}, O8 = {d,e,f}. Im Code ab 0 nummeriert."""

import sys
from itertools import combinations
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from itw_aufgaben import handmatrix  # noqa: E402
from itw_core import Problem  # noqa: E402
from itw_rng import SplitMix64  # noqa: E402


@pytest.fixture
def hand() -> Problem:
    return handmatrix().problem


def brute_force(problem: Problem) -> set:
    """Alle exakten Überdeckungen durch Aufzählen aller Teilmengen (ohne Bitmasken)."""
    gefunden = set()
    for k in range(problem.n_options + 1):
        for auswahl in combinations(range(problem.n_options), k):
            belegt = [i for o in auswahl for i in problem.options[o]]
            if len(belegt) == len(set(belegt)) and set(range(problem.n_primary)) <= set(belegt):
                gefunden.add(frozenset(auswahl))
    return gefunden


def mengen_suche(problem: Problem, zweig=None, leer=None, einer=None, regel="kleinste", gleichstand="klein"):
    """Algorithmus X mit drei Rollen auf Python-Mengen, ohne den Kern und ohne die Wahl-Einheiten.
    Gibt (Lösungen als Menge, Knoten, gesetzte Optionen in Reihenfolge, gelesene Längen)."""
    prim = range(problem.n_primary)
    zweig = set(prim if zweig is None else zweig)
    leer = set(prim if leer is None else leer)
    einer = set(prim if einer is None else einer)
    loesungen, spur, gewaehlt = set(), [], []
    gelesen = [0]

    def wahl(offen, rest):
        liste = {i: [o for o in rest if i in problem.options[o]] for i in offen}
        if not leer and not einer and regel == "fest":
            kandidaten = [i for i in offen if i in zweig]
            return (kandidaten[0], liste[kandidaten[0]]) if kandidaten else (None, [])
        angesehen = []
        for i in offen:
            if i not in zweig | leer | einer:
                continue
            angesehen.append(i)
            if i in leer and not liste[i]:
                gelesen[0] += len(angesehen)
                return i, []
            if not leer and i in einer and len(liste[i]) == 1:
                break
        gelesen[0] += len(angesehen)
        eins = [i for i in angesehen if i in einer and len(liste[i]) == 1]
        if eins:
            i = eins[0] if gleichstand == "klein" else eins[-1]
            return i, liste[i]
        kandidaten = [i for i in angesehen if i in zweig]
        if not kandidaten:
            return None, []
        if regel == "fest":
            return kandidaten[0], liste[kandidaten[0]]
        kurz = min(len(liste[i]) for i in kandidaten)
        gleich = [i for i in kandidaten if len(liste[i]) == kurz]
        i = gleich[0] if gleichstand == "klein" else gleich[-1]
        return i, liste[i]

    def rec(offen, rest):
        if not offen:
            loesungen.add(frozenset(gewaehlt))
            return
        _, optionen = wahl(offen, rest)
        for o in optionen:
            spur.append(o)
            gewaehlt.append(o)
            belegt = set(problem.options[o])
            rec([i for i in offen if i not in belegt], [q for q in rest if not belegt & set(problem.options[q])])
            gewaehlt.pop()

    rec(list(prim), list(range(problem.n_options)))
    return loesungen, len(spur), spur, gelesen[0]


def zufallsaufgabe(seed: int, max_items: int = 8, max_optionen: int = 11) -> Problem:
    """Kleine Zufallsaufgabe mit primären und sekundären Items; jede Option hat mindestens ein primäres."""
    rng = SplitMix64(seed)
    n_items = 3 + rng.below(max_items - 2)
    n_primary = 1 + rng.below(n_items)
    optionen = []
    for _ in range(1 + rng.below(max_optionen)):
        option = {i for i in range(n_items) if rng.below(3) == 0} or {rng.below(n_items)}
        if not any(i < n_primary for i in option):
            option.add(rng.below(n_primary))
        optionen.append(tuple(sorted(option)))
    return Problem(tuple(f"i{i}" for i in range(n_items)), n_primary, tuple(optionen))
