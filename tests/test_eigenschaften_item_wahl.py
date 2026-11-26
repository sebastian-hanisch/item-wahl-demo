"""Eigenschaften, die ohne bekanntes Ergebnis gelten müssen (feste Zufalls-Seeds)."""

import os
import subprocess
import sys
from pathlib import Path

import itw_aufgaben as A
import itw_wahl as W
from conftest import brute_force, zufallsaufgabe
from itw_core import Problem, item_mask
from itw_rng import SplitMix64
from itw_suche import STUFEN, leiter_lauf, suche
from itw_summe import summe

ROOT = Path(__file__).resolve().parent.parent


def _gemischt(problem, seed):
    optionen = list(problem.options)
    SplitMix64(seed).shuffle(optionen)
    return Problem(problem.items, problem.n_primary, tuple(optionen))


def _mengen(problem, found):
    return {frozenset(problem.options[o] for o in s) for s in found}


def test_bei_deterministischer_regel_aendert_die_optionsfolge_weder_knoten_noch_loesungen():
    probleme = [zufallsaufgabe(s, 10, 16) for s in range(50)] + [A.aufgabe(k).problem for k in ("q6", "q8", "dom44")]
    for k, problem in enumerate(probleme):
        anders = _gemischt(problem, 900 + k)
        for stufe in STUFEN:
            a = leiter_lauf(problem, stufe, store_limit=None)
            b = leiter_lauf(anders, stufe, store_limit=None)
            assert (a.nodes, a.gelesen, a.solutions) == (b.nodes, b.gelesen, b.solutions), (k, stufe)
            assert _mengen(problem, a.found) == _mengen(anders, b.found)


def test_jede_zulaessige_rollenbelegung_liefert_dieselben_loesungen():
    for key in ("q5", "q6", "dom34"):
        puzzle = A.aufgabe(key)
        problem = puzzle.problem
        if puzzle.kind != "queens":
            continue
        eng = range(puzzle.rows)
        assert W.pruefe_voraussetzung(problem, eng, A.klassen_fuer(key, puzzle))
        erwartet = {frozenset(s) for s in suche(problem, store_limit=None).found}
        alle = (1 << problem.n_primary) - 1
        for zweig in (item_mask(eng), item_mask(range(puzzle.rows, 2 * puzzle.rows)), alle):
            for leer in (item_mask(eng), alle, 0):
                for eins in (item_mask(eng), alle, 0):
                    r = suche(problem, W.Rollen(zweig, leer, eins), store_limit=None)
                    assert {frozenset(s) for s in r.found} == erwartet


def test_pruefungen_verlieren_nie_loesungen_egal_welche_menge():
    for seed in range(80):
        problem = zufallsaufgabe(seed)
        alle = (1 << problem.n_primary) - 1
        rng = SplitMix64(seed + 11)
        erwartet = brute_force(problem)
        for _ in range(3):
            leer = rng.below(alle + 1)
            eins = rng.below(alle + 1)
            r = suche(problem, W.Rollen(alle, leer, eins), store_limit=None)
            assert {frozenset(s) for s in r.found} == erwartet


def test_gegenprobe_ohne_voraussetzung_gehen_loesungen_verloren():
    puzzle = A.aufgabe("q6")
    problem = puzzle.problem
    halbe = range(3)
    assert not W.pruefe_voraussetzung(problem, halbe, A.klassen_fuer("q6", puzzle))
    alle = (1 << problem.n_primary) - 1
    eng = suche(problem, W.Rollen(item_mask(halbe), alle, alle))
    assert eng.solutions < suche(problem).solutions == 4


def test_zulaessige_klassen_verlieren_bei_pentomino_keine_loesung():
    puzzle = A.aufgabe("p320g")
    problem = puzzle.problem
    alle = (1 << problem.n_primary) - 1
    r = suche(problem, W.Rollen(item_mask(range(60)), alle, alle))
    assert r.solutions == suche(problem).solutions == 2


def test_summe_mit_unloesbarem_teil_hat_keine_loesung():
    for a, b in (("ring", "dreieck"), ("q6", "m4"), ("dom26", "m6")):
        ab, _, _ = summe(A.aufgabe(a).problem, A.aufgabe(b).problem)
        assert suche(ab).solutions == 0


def test_damen_nebendiagonale_dreht_die_item_nummern_um():
    """Spiegeln an der Nebendiagonalen, (r, c) -> (n-1-c, n-1-r), bildet Item i (Reihen, dann Spalten) auf 2n-1-i ab und
    jede Option wieder auf eine Option mit denselben Arten von Diagonalen: kleinste und größte Nummer geben deshalb bei
    gleichem Gleichstand auch unter Einer-Listen dieselbe Knotenzahl."""
    for n in range(4, 11):
        puzzle = A.aufgabe(f"q{n}")
        problem = puzzle.problem
        optionen = {frozenset(o) for o in problem.options}
        diag_a = range(2 * n, 4 * n - 1)
        for o, option in enumerate(problem.options):
            r, c = divmod(o, n)
            bild_o = (n - 1 - c) * n + (n - 1 - r)
            bild = problem.options[bild_o]
            assert frozenset(bild) in optionen
            assert {i for i in bild if i < 2 * n} == {2 * n - 1 - i for i in option if i < 2 * n}
            assert sum(i in diag_a for i in bild) == 1
        assert suche(problem, None, "kleinste", "klein").nodes == suche(problem, None, "kleinste", "gross").nodes


def test_gleicher_zufalls_seed_in_zwei_prozessen():
    skript = ("import sys; sys.path.insert(0, sys.argv[1]); import itw_laeufe as L, itw_aufgaben as A;"
              "p = A.aufgabe('q8').problem;"
              "print(L.zufall_lauf(p, True, 3)['knoten'], L.gleichstand_lauf(p, 'zufall', 3), L.sudoku(5).problem.n_options)")
    ausgaben = []
    for hashseed in ("1", "2"):
        env = dict(os.environ, PYTHONHASHSEED=hashseed)
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", skript, str(ROOT)], capture_output=True, text=True, env=env,
                           stdin=subprocess.DEVNULL, timeout=120)
        assert r.returncode == 0, r.stderr
        ausgaben.append(r.stdout)
    assert ausgaben[0] == ausgaben[1]
