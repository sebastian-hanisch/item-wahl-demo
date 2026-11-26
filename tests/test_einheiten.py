"""Je Einheit ein Handtest an der Mini-Instanz (DEMO-PLAYBOOK §1b) und ein Zweig-Test: jede Rolle ändert etwas."""

import pytest

import itw_aufgaben as A
import itw_wahl as W
from itw_core import apply_option, build_masks, item_mask, root_state
from itw_dlx import VARIANTEN, ZaehlMatrix, break_even, messe
from itw_rng import SplitMix64
from itw_suche import STUFEN, aufzeichnung, leiter_lauf, suche
from itw_sudoku import latein_problem, ziffern_zuerst
from itw_summe import blockformel, blockweise, summe

A_, B_, C_, D_, E_, F_ = range(6)


def _wurzel(problem):
    masks = build_masks(problem)
    return masks, root_state(masks)


def test_laengen_an_der_wurzel_der_handmatrix(hand):
    masks, state = _wurzel(hand)
    assert W.laengen(masks, state, masks.primary) == [(A_, 3), (B_, 4), (C_, 3), (D_, 6), (E_, 2), (F_, 2)]


def test_laengen_nur_der_offenen_items_der_menge(hand):
    masks, state = _wurzel(hand)
    state = apply_option(masks, state, 1)            # {a, c, e} gesetzt
    assert [i for i, _ in W.laengen(masks, state, masks.primary)] == [B_, D_, F_]
    assert [i for i, _ in W.laengen(masks, state, item_mask([F_, A_]))] == [F_]


def test_laengen_endet_frueh_bei_null_oder_einer(hand):
    masks, state = _wurzel(hand)
    nach_ad = apply_option(masks, state, 2)          # {a, d}: danach ist e leer (von b, c, e, f)
    paare = W.laengen(masks, nach_ad, masks.primary)
    assert paare == [(B_, 1), (C_, 1), (E_, 0), (F_, 0)]
    assert W.laengen(masks, nach_ad, masks.primary, stopp_bei_null=masks.primary) == [(B_, 1), (C_, 1), (E_, 0)]
    assert W.laengen(masks, nach_ad, masks.primary, stopp_bei_eins=masks.primary) == [(B_, 1)]


def test_leere_liste(hand):
    masks, state = _wurzel(hand)
    paare = W.laengen(masks, apply_option(masks, state, 2), masks.primary)
    assert W.leere_liste(paare, masks.primary) == E_
    assert W.leere_liste(paare, item_mask([B_, C_, F_])) == F_      # nur die Menge zählt
    assert W.leere_liste(paare, item_mask([B_, C_])) is None


def test_einer_item(hand):
    masks, state = _wurzel(hand)
    paare = W.laengen(masks, apply_option(masks, state, 1), masks.primary)  # nach {a c e}: b 1? d 1? f 1
    assert dict(paare)[F_] == 1
    assert W.einer_item(paare, item_mask([F_])) == F_
    assert W.einer_item(paare, 0) is None


def test_einer_item_mit_gleichstand(hand):
    paare = [(1, 1), (3, 2), (4, 1)]
    assert W.einer_item(paare, 0b11111) == 1
    assert W.einer_item(paare, 0b11111, "gross") == 4
    assert W.einer_item(paare, 0b11111, "zufall", SplitMix64(1)) in (1, 4)


def test_verzweigungs_item_kleinste_fest_zufall(hand):
    masks, state = _wurzel(hand)
    paare = W.laengen(masks, state, masks.primary)
    assert W.verzweigungs_item(paare, masks.primary, "kleinste") == (E_, 2)
    assert W.verzweigungs_item(paare, masks.primary, "kleinste", "gross") == (F_, 2)
    assert W.verzweigungs_item(paare, masks.primary, "fest") == (A_, 3)
    assert W.verzweigungs_item(paare, item_mask([B_, D_]), "kleinste") == (B_, 4)
    assert W.verzweigungs_item(paare, 0, "kleinste") is None
    gezogen = {W.verzweigungs_item(paare, masks.primary, "zufall", rng=SplitMix64(s))[0] for s in range(40)}
    assert gezogen == {A_, B_, C_, D_, E_, F_}
    with pytest.raises(ValueError):
        W.verzweigungs_item(paare, masks.primary, "unsinn")
    with pytest.raises(ValueError):
        W.gleichstand_wahl([1, 2], "unsinn")


def test_waehle_setzt_die_drei_rollen_zusammen(hand):
    masks, state = _wurzel(hand)
    alle = masks.primary
    assert W.waehle(masks, state, W.Rollen(alle, alle, alle), "kleinste") == W.Wahl(E_, 2, "kleinste", 6)
    assert W.waehle(masks, state, W.Rollen(alle, 0, 0), "fest") == W.Wahl(A_, 3, "nummer", 0)
    nach_ad = apply_option(masks, state, 2)
    assert W.waehle(masks, nach_ad, W.Rollen(alle, alle, alle), "fest") == W.Wahl(E_, 0, "leer", 3)
    assert W.waehle(masks, nach_ad, W.Rollen(alle, 0, alle), "fest") == W.Wahl(B_, 1, "einer", 1)
    nach_ace = apply_option(masks, state, 1)
    assert W.waehle(masks, nach_ace, W.Rollen(alle, alle, alle), "fest").grund == "einer"
    assert W.waehle(masks, nach_ace, W.Rollen(alle, alle, alle), "fest").item == F_


def test_waehle_ohne_offenes_item_der_menge(hand):
    masks, state = _wurzel(hand)
    nach_ace = apply_option(masks, state, 1)
    assert W.waehle(masks, nach_ace, W.Rollen(item_mask([A_, C_]), 0, 0), "fest").item is None
    assert W.waehle(masks, nach_ace, W.Rollen(item_mask([A_]), masks.primary, 0), "kleinste").grund == "keine"


def test_setzen_laesst_den_alten_zustand_unveraendert(hand):
    masks, state = _wurzel(hand)
    vorher = tuple(state)
    neu = apply_option(masks, state, 0)
    assert tuple(state) == vorher and neu != state


# ------------------------------------------------------------------------------------------------ Leiter von Hand (H1)

SPUREN = {"fest": [0, 1, 4, 5, 2, 3], "fest+leer": [0, 1, 4, 5, 2], "fest+leer+einer": [0, 1, 5, 2], "kleinste": [1, 5, 7]}


@pytest.mark.parametrize("stufe", STUFEN)
def test_leiter_an_der_handmatrix_setzt_die_optionen_in_dieser_reihenfolge(hand, stufe):
    record = aufzeichnung(hand, stufe)
    assert [f.via for f in record.frames if f.via is not None] == SPUREN[stufe]
    assert not record.truncated
    r = leiter_lauf(hand, stufe, store_limit=None)
    assert r.nodes == len(SPUREN[stufe]) and set(r.found) == {(1, 5)}


def test_leiter_handmatrix_gruende_der_wurzel(hand):
    assert aufzeichnung(hand, "kleinste").frames[0].grund == "kleinste"
    assert aufzeichnung(hand, "fest").frames[0].grund == "nummer"
    assert aufzeichnung(hand, "fest+leer+einer").frames[0].grund == "nummer"


def test_jede_rolle_aendert_auf_der_handmatrix_die_knotenzahl(hand):
    knoten = [leiter_lauf(hand, s).nodes for s in STUFEN]
    assert knoten == [6, 5, 4, 3]


def test_aufzeichnung_wird_bei_zu_vielen_zustaenden_gekuerzt(hand):
    record = aufzeichnung(hand, "fest", max_frames=3)
    assert len(record.frames) == 3 and record.truncated


def test_gelesen_zaehlt_nur_angesehene_laengen(hand):
    assert leiter_lauf(hand, "fest").gelesen == 0
    assert leiter_lauf(hand, "kleinste").gelesen == 10          # 6 an der Wurzel, 3 nach {a c e}, 1 vor der Sackgasse


# ------------------------------------------------------------------------------------------------ Voraussetzung

def test_voraussetzung_damen():
    puzzle = A.aufgabe("q4")
    klassen = A.klassen_fuer("q4", puzzle)
    assert W.klassen_sind_gleichwertig(puzzle.problem, klassen)
    assert W.pruefe_voraussetzung(puzzle.problem, range(4), klassen)              # Reihen
    assert W.pruefe_voraussetzung(puzzle.problem, range(8), klassen)              # alle primären
    assert not W.pruefe_voraussetzung(puzzle.problem, range(2), klassen)          # halbe Reihen
    assert not W.pruefe_voraussetzung(puzzle.problem, [0, 1, 4, 5], klassen)      # zwei Reihen und zwei Spalten


def test_voraussetzung_pentomino_felder_und_teile():
    puzzle = A.aufgabe("p320")
    klassen = A.klassen_fuer("p320", puzzle)
    assert W.pruefe_voraussetzung(puzzle.problem, range(60), klassen)
    assert W.pruefe_voraussetzung(puzzle.problem, range(60, 72), klassen)
    assert not W.pruefe_voraussetzung(puzzle.problem, range(59), klassen)


def test_voraussetzung_ohne_gleichwertige_klassen():
    hand = A.handmatrix().problem
    assert W.pruefe_voraussetzung(hand, range(6))
    assert not W.pruefe_voraussetzung(hand, range(5))
    assert not W.klassen_sind_gleichwertig(hand, {"a": (0, 1, 2), "b": (3, 4, 5)})
    assert not W.klassen_sind_gleichwertig(hand, {"a": (0, 1)})                    # deckt nicht alle Items
    assert not W.klassen_sind_gleichwertig(hand, {})


# ------------------------------------------------------------------------------------------------ zweite Nummerierung

def test_ziffern_zuerst_am_leeren_2x2_quadrat():
    """Von Hand: Items 0 bis 3 Zellen, 4 bis 7 Zeile-Zeichen, 8 bis 11 Spalte-Zeichen. Danach stehen die acht Zeichen-Items
    in alter Folge auf 0 bis 7 und die Zellen auf 8 bis 11."""
    vorher = latein_problem(2, {})
    nachher = ziffern_zuerst(vorher)
    assert vorher.problem.options[1] == (0, 5, 9) and nachher.problem.options[1] == (1, 5, 8)    # Zelle (0,0), Zeichen 1
    assert vorher.problem.options[6] == (3, 6, 10) and nachher.problem.options[6] == (2, 6, 11)  # Zelle (1,1), Zeichen 0
    assert nachher.klassen == {"Zellen": (8, 9, 10, 11), "Zeile-Zeichen": (0, 1, 2, 3), "Spalte-Zeichen": (4, 5, 6, 7)}
    assert nachher.problem.items[8:] == vorher.problem.items[:4] and nachher.problem.items[:8] == vorher.problem.items[4:]
    assert (nachher.n_zellen, nachher.vorgaben, nachher.problem.n_options) == (4, 0, 8)
    assert ziffern_zuerst(nachher) == nachher                                                    # Zellen stehen schon hinten
    assert suche(nachher.problem).solutions == suche(vorher.problem).solutions == 2
    assert W.pruefe_voraussetzung(nachher.problem, nachher.klassen["Zellen"], nachher.klassen)


# ------------------------------------------------------------------------------------------------ zwei Aufgaben

def test_summe_nummerierung():
    a, b = A.ring().problem, A.dreieck().problem
    ab, ia, ib = summe(a, b)
    assert ia == (0, 1, 2, 3) and ib == (4, 5, 6) and ab.n_primary == 7 and ab.n_options == 7
    assert ab.items[0] == "A:a" and ab.items[4] == "B:e"
    queens_sum, qa, qb = summe(A.aufgabe("q4").problem, A.ring().problem)
    assert queens_sum.n_primary == 12 and qb == (8, 9, 10, 11)
    assert all(i < queens_sum.n_primary for i in queens_sum.options[-1])


def test_blockweise_h2_ring_und_dreieck():
    a, b = A.ring().problem, A.dreieck().problem
    ab, ia, ib = summe(a, b)
    ba, ja, jb = summe(b, a)
    assert blockweise(ab, [ia, ib]).nodes == 8 == blockformel(4, 2, 2)
    assert blockweise(ab, [ib, ia]).nodes == 2 == blockformel(2, 0, 4)
    from itw_core import solve
    assert solve(ab).nodes == 8 and solve(ba).nodes == 2


# ------------------------------------------------------------------------------------------------ Dancing Links

def test_dlx_varianten_an_der_handmatrix(hand):
    werte = {v: messe(hand, v) for v in VARIANTEN}
    assert werte["fest"] == {"knoten": 6, "updates": werte["fest"]["updates"], "gelesen": 0, "loesungen": 1, "abbruch": False}
    assert werte["kleinste"]["knoten"] == werte["ab0"]["knoten"] == 3
    assert werte["ab0"]["updates"] == werte["kleinste"]["updates"]
    assert werte["ab0"]["gelesen"] <= werte["kleinste"]["gelesen"]
    assert all(w["loesungen"] == 1 for w in werte.values())


def test_dlx_ab1_nimmt_die_erste_liste_mit_hoechstens_einer(hand):
    matrix = ZaehlMatrix(hand, "ab1")
    # an der Wurzel hat kein Item höchstens eine Option: wie die kleinste Liste (e), 6 Längen
    assert matrix.choose() == E_ and matrix.lengths_read == 6
    matrix.cover(E_)
    matrix.lengths_read = 0
    gewaehlt = matrix.choose()
    assert matrix.length[gewaehlt + 1] == min(matrix.length[i + 1] for i in matrix.open_items())
    with pytest.raises(ValueError):
        ZaehlMatrix(hand, "unsinn")


def test_break_even():
    assert break_even(30577, 21121, 7104) == pytest.approx(9456 / 7104)
    assert break_even(10, 12, 5) is None and break_even(10, 5, 0) is None and break_even(10, 10, 3) is None


def test_zufall_hat_einen_seed(hand):
    p = A.aufgabe("q6").problem
    alle = p.n_primary
    rollen = W.Rollen((1 << alle) - 1, 0, 0)
    a = suche(p, rollen, "zufall", seed=5).nodes
    assert a == suche(p, rollen, "zufall", seed=5).nodes
    assert len({suche(p, rollen, "zufall", seed=s).nodes for s in range(1, 8)}) > 1
