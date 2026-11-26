"""Orakel: unabhängige Rechenwege gegen die Suche mit zerlegter Wahl und gegen die Zähler der Dancing Links.

* alle Teilmengen der Optionen (Lösungsmengen),
* eine zweite Suche auf Python-Mengen ohne Kern und ohne die Wahl-Einheiten (Knoten, Reihenfolge, gelesene Längen),
* eine Aushängungsrechnung allein aus Mengen,
* ein Rückwärtsverfolger für Sudokus (Eindeutigkeit),
* veröffentlichte Zählwerte (n Damen OEIS A000170, Dominopflasterungen OEIS A004003, Pentomino 3×20)."""

import pytest

import itw_aufgaben as A
import itw_laeufe as L
from conftest import brute_force, mengen_suche, zufallsaufgabe
from itw_core import item_mask, solve
from itw_dlx import messe
from itw_suche import STUFEN, leiter_lauf, suche
from itw_summe import blockformel, blockweise, summe
from itw_sudoku import sudoku, sudoku_gitter
from itw_wahl import Rollen

KLEINE = [A.handmatrix().problem, A.ring().problem, A.dreieck().problem, A.aufgabe("dom22").problem,
          A.aufgabe("dom23").problem, A.aufgabe("q4").problem]


def _alle_laeufe(problem):
    """Jede Stufe, jeder Gleichstand und die Zufallsregel mit und ohne Prüfungen."""
    alle = (1 << problem.n_primary) - 1
    for s in STUFEN:
        yield s, leiter_lauf(problem, s, store_limit=None)
    for g in ("klein", "gross", "zufall"):
        yield f"kleinste {g}", suche(problem, None, "kleinste", g, seed=7, store_limit=None)
    for leer, eins in ((0, 0), (alle, alle)):
        yield "zufall", suche(problem, Rollen(alle, leer, eins), "zufall", seed=3, store_limit=None)


@pytest.mark.parametrize("problem", KLEINE, ids=lambda p: f"{p.n_items}-{p.n_options}")
def test_jede_wahl_findet_genau_die_teilmengen_loesungen(problem):
    erwartet = brute_force(problem)
    for name, r in _alle_laeufe(problem):
        assert {frozenset(s) for s in r.found} == erwartet and r.solutions == len(erwartet), name


def test_jede_wahl_auf_zufallsaufgaben_mit_sekundaeren_items():
    loesbar = 0
    for seed in range(150):
        problem = zufallsaufgabe(seed)
        erwartet = brute_force(problem)
        loesbar += bool(erwartet)
        for name, r in _alle_laeufe(problem):
            assert {frozenset(s) for s in r.found} == erwartet, (seed, name)
    assert loesbar > 40


@pytest.mark.parametrize("kombi", ["AAA", "EAA", "AEA", "AAE", "EEE"])
def test_zweite_suche_auf_mengen_stimmt_in_knoten_reihenfolge_und_gelesen(kombi):
    for seed in range(80):
        problem = zufallsaufgabe(1000 + seed)
        eng = range(0, problem.n_primary, 2)                    # beliebige Teilmenge: gleiche Regeln in beiden Rechenwegen
        mengen = {"E": set(eng), "A": set(range(problem.n_primary))}
        zweig, leer, einer = (mengen[z] for z in kombi)
        _, knoten, spur, gelesen = mengen_suche(problem, zweig, leer, einer)
        frames = []
        r = suche(problem, Rollen(item_mask(sorted(zweig)), item_mask(sorted(leer)), item_mask(sorted(einer))),
                  aufzeichnen=frames, max_frames=10**6)
        assert r.nodes == knoten and r.gelesen == gelesen, seed
        assert [f.via for f in frames if f.via is not None] == spur, seed


@pytest.mark.parametrize("stufe", STUFEN)
def test_leiter_gegen_mengen_suche_auf_damen_und_zufall(stufe):
    rollen = {"fest": ((), ()), "fest+leer": (None, ()), "fest+leer+einer": (None, None), "kleinste": (None, None)}[stufe]
    regel = "kleinste" if stufe == "kleinste" else "fest"
    probleme = [A.aufgabe(k).problem for k in ("q5", "q6", "q7", "q8")] + [zufallsaufgabe(s) for s in range(60)]
    for problem in probleme:
        _, knoten, _, gelesen = mengen_suche(problem, None, *rollen, regel=regel)
        r = leiter_lauf(problem, stufe)
        assert r.nodes == knoten
        if stufe != "fest":
            assert r.gelesen == gelesen


def test_gleichstand_gross_gegen_mengen_suche():
    for seed in range(60):
        problem = zufallsaufgabe(500 + seed)
        _, knoten, spur, _ = mengen_suche(problem, gleichstand="gross")
        frames = []
        r = suche(problem, None, "kleinste", "gross", aufzeichnen=frames, max_frames=10**6)
        assert r.nodes == knoten and [f.via for f in frames if f.via is not None] == spur, seed


def test_enden_der_leiter_sind_itw_core_solve():
    for key in ("q6", "q8", "dom44", "p320"):
        problem = A.aufgabe(key).problem
        assert leiter_lauf(problem, "kleinste").nodes == solve(problem).nodes
        assert leiter_lauf(problem, "fest").nodes == solve(problem, rule="first").nodes


# ------------------------------------------------------------------------------------------------ Dancing Links

def _aushaengungen(problem, regel):
    """Aushängungen allein aus Mengen: je gedecktes Item j in der Restmenge S: 1 + sum(len(o) - 1) über o in S mit j."""
    zaehler = {"updates": 0, "gelesen": 0, "knoten": 0}

    def decke(j, rest):
        zaehler["updates"] += 1 + sum(len(problem.options[o]) - 1 for o in rest if j in problem.options[o])
        return [o for o in rest if j not in problem.options[o]]

    def rec(offen, rest):
        if not offen:
            return
        listen = {i: [o for o in rest if i in problem.options[o]] for i in offen}
        if regel == "fest":
            item = offen[0]
        else:
            zaehler["gelesen"] += len(offen)
            item = min(offen, key=lambda i: (len(listen[i]), i))
        if not listen[item]:
            return
        ohne = decke(item, rest)
        for o in listen[item]:
            zaehler["knoten"] += 1
            r = ohne
            for j in problem.options[o]:
                if j != item:
                    r = decke(j, r)
            rec([i for i in offen if i not in problem.options[o]], r)

    rec(list(range(problem.n_primary)), list(range(problem.n_options)))
    return zaehler


@pytest.mark.parametrize("variante", ["fest", "kleinste"])
def test_dlx_zaehler_gegen_rechnung_aus_mengen(variante):
    probleme = [A.handmatrix().problem, A.aufgabe("q6").problem, A.aufgabe("dom34").problem] + [zufallsaufgabe(s) for s in range(80)]
    for problem in probleme:
        erwartet = _aushaengungen(problem, variante)
        werte = messe(problem, variante)
        assert (werte["knoten"], werte["updates"], werte["gelesen"]) == (erwartet["knoten"], erwartet["updates"], erwartet["gelesen"])


def test_dlx_abbruch_bei_null_aendert_den_baum_nie():
    for seed in range(60):
        problem = zufallsaufgabe(seed)
        ganz, ab0 = messe(problem, "kleinste"), messe(problem, "ab0")
        assert (ganz["knoten"], ganz["updates"], ganz["loesungen"]) == (ab0["knoten"], ab0["updates"], ab0["loesungen"])
        assert ab0["gelesen"] <= ganz["gelesen"]


def test_dlx_ab1_findet_alle_loesungen():
    for seed in range(60):
        problem = zufallsaufgabe(seed)
        assert messe(problem, "ab1")["loesungen"] == len(brute_force(problem))


# ------------------------------------------------------------------------------------------------ Blockformel, Sudoku, Zählwerte

def test_blockformel_auf_zufallssummen():
    for seed in range(60):
        a, b = zufallsaufgabe(seed), zufallsaufgabe(seed + 5000)
        ab, ia, ib = summe(a, b)
        ra, rb = solve(a), solve(b)
        assert blockweise(ab, [ia, ib]).nodes == blockformel(ra.nodes, ra.solutions, rb.nodes), seed
        assert blockweise(ab, [ib, ia]).nodes == blockformel(rb.nodes, rb.solutions, ra.nodes), seed
        assert solve(ab).solutions == ra.solutions * rb.solutions


def _sudoku_loesungen(gitter, grenze=2):
    """Einfaches Zurückverfolgen über Zellen (erste leere Zelle), ohne exakte Überdeckung."""
    g = list(gitter)
    zahl = 0

    def erlaubt(z, d):
        r, c = divmod(z, 9)
        return all(g[r * 9 + k] != d and g[k * 9 + c] != d for k in range(9)) and all(
            g[(r // 3 * 3 + i) * 9 + c // 3 * 3 + j] != d for i in range(3) for j in range(3))

    def rec():
        nonlocal zahl
        beste, kandidaten = None, None
        for z in range(81):
            if not g[z]:
                k = [d for d in range(1, 10) if erlaubt(z, d)]
                if kandidaten is None or len(k) < len(kandidaten):
                    beste, kandidaten = z, k
        if beste is None:
            zahl += 1
            return
        for d in kandidaten:
            g[beste] = d
            rec()
            g[beste] = 0
            if zahl >= grenze:
                return

    rec()
    return zahl


@pytest.mark.parametrize("seed", [1, 2, 7, 14, 31, 40])
def test_sudoku_raetsel_sind_eindeutig_und_minimal(seed):
    gitter = sudoku_gitter(seed)
    assert _sudoku_loesungen(gitter) == 1
    vorgaben = [i for i, v in enumerate(gitter) if v]
    for i in vorgaben[::6]:
        ohne = list(gitter)
        ohne[i] = 0
        assert _sudoku_loesungen(ohne) == 2


def test_sudoku_erste_loesung_ist_eine_exakte_ueberdeckung():
    from itw_core import is_exact_cover
    r = sudoku(3)
    lauf = suche(r.problem, store_limit=None)
    assert lauf.solutions == 1 and is_exact_cover(r.problem, lauf.found[0]) and len(lauf.found[0]) == r.n_zellen


def test_veroeffentlichte_zaehlwerte():
    for n, soll in ((4, 2), (5, 10), (6, 4), (7, 40), (8, 92), (9, 352), (10, 724)):
        assert solve(A.aufgabe(f"q{n}").problem).solutions == soll
    assert solve(A.aufgabe("dom44").problem).solutions == 36
    assert solve(A.aufgabe("p320").problem).solutions == 2


def test_externe_gegenprobe_knuth_zeilenweise():
    """Knuth (TAOCP, Vorabheft zu Dancing Links; nicht eingesehen) wird für die Anordnung 20×3 mit fester Feldfolge die
    Zahl 71 191 Knoten mit Wurzel zugeschrieben (alle vier Lagen von V)."""
    from itw_instanzen import pentomino
    r = solve(pentomino(3, 20, fix_v=False).problem, rule="first")
    assert r.nodes + 1 == 71191 and r.solutions == 8


def test_gestrichene_optionen_kommen_in_keiner_loesung_vor():
    voll, weg = A.aufgabe("p320"), A.aufgabe("p320g")
    behalten = set(weg.problem.options)
    gefunden = solve(voll.problem, store_limit=None).found
    assert all(voll.problem.options[o] in behalten for s in gefunden for o in s)
    assert (voll.problem.n_options, weg.problem.n_options) == (1182, 716)
    assert solve(weg.problem).solutions == solve(voll.problem).solutions == 2


def test_springen_klasse_gegen_nachrechnen():
    for s in range(1, 30):
        e = L.spring_summe(L.SPRING_FAMILIEN[1], s)
        lo, hi = sorted((e["ab"], e["ba"]))
        erwartet = "eine" if e["knoten"] in (lo, hi) else "unter" if e["knoten"] < lo else "ueber" if e["knoten"] > hi else "zwischen"
        assert e["klasse"] == erwartet
