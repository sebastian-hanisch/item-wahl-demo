"""Randfälle: keine Option, leere Liste an der Wurzel, alles gedeckt, Gleichstand aller Listen, Budget, leere Rollen."""

import pytest

import itw_aufgaben as A
from itw_core import Problem, build_masks, root_state
from itw_dlx import VARIANTEN, messe
from itw_suche import STUFEN, aufzeichnung, leiter_lauf, suche
from itw_sudoku import loesungen_bis, sudoku_problem
from itw_summe import summe
from itw_wahl import Rollen, laengen, waehle


def test_keine_option():
    p = Problem(("a",), 1, ())
    for s in STUFEN:
        r = leiter_lauf(p, s)
        assert (r.nodes, r.solutions, r.dead_ends) == (0, 0, 1)
    assert all(messe(p, v)["knoten"] == 0 for v in VARIANTEN)


def test_ein_item_eine_option():
    p = Problem(("a",), 1, ((0,),))
    for s in STUFEN:
        r = leiter_lauf(p, s, store_limit=None)
        assert (r.nodes, r.solutions, r.found) == (1, 1, ((0,),))


def test_item_mit_leerer_liste_an_der_wurzel():
    p = Problem(("a", "b"), 2, ((0,),))
    assert leiter_lauf(p, "kleinste").nodes == 0
    assert leiter_lauf(p, "fest+leer").nodes == 0
    assert leiter_lauf(p, "fest").nodes == 1           # die feste Folge setzt erst a, dann sieht sie b leer


def test_keine_primaeren_items_ist_sofort_geloest():
    p = Problem((), 0, ())
    for s in STUFEN:
        r = leiter_lauf(p, s)
        assert (r.nodes, r.solutions) == (0, 1)


def test_gleichstand_aller_listen():
    p = A.ring().problem                                 # jedes Item hat Länge 2
    masks = build_masks(p)
    alle = masks.primary
    assert waehle(masks, root_state(masks), Rollen(alle, alle, alle), "kleinste", "klein").item == 0
    assert waehle(masks, root_state(masks), Rollen(alle, alle, alle), "kleinste", "gross").item == 3


def test_budget_abbruch_zaehlt_als_untergrenze():
    p = A.aufgabe("q8").problem
    r = leiter_lauf(p, "fest", node_budget=50)
    assert r.aborted and r.nodes == 50
    assert leiter_lauf(p, "fest", node_budget=2056).aborted is False       # genau am Budget: fertig
    assert leiter_lauf(p, "fest", node_budget=2055).aborted is True
    r = leiter_lauf(p, "kleinste", node_budget=0)
    assert r.aborted and r.nodes == 0
    assert messe(p, "kleinste", node_budget=10)["abbruch"]


def test_leere_rollenmengen():
    p = A.aufgabe("q4").problem
    alle = (1 << p.n_primary) - 1
    assert suche(p, Rollen(0, 0, 0), "fest").solutions == 0            # keine Verzweigungsmenge: nichts zu wählen
    assert suche(p, Rollen(alle, 0, 0), "fest").solutions == 2


def test_laengen_leere_menge():
    masks = build_masks(A.ring().problem)
    assert laengen(masks, root_state(masks), 0) == []


def test_loesungen_bis_und_sudoku_gitter_grenzen():
    with pytest.raises(ValueError):
        sudoku_problem([0] * 80)
    voll = sudoku_problem([0] * 81)
    assert voll.problem.n_options == 729 and voll.n_zellen == 81
    assert loesungen_bis(voll.problem, 2) == 2
    assert loesungen_bis(A.dreieck().problem, 2) == 0


def test_summe_mit_leerer_aufgabe():
    p = Problem((), 0, ())
    ab, ia, ib = summe(p, A.ring().problem)
    assert ia == () and len(ib) == 4 and suche(ab).solutions == 2


def test_aufzeichnung_einer_unloesbaren_aufgabe():
    record = aufzeichnung(A.dreieck().problem, "kleinste")
    assert record.frames[-1].kind == "dead" and not any(f.kind == "solution" for f in record.frames)
