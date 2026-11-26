"""Zwei unabhängige Aufgaben in einer Matrix (direkte Summe) und die blockweise Wahl (nur Standardbibliothek und `itw_core`).

**Blockweise** heißt: die kürzeste Liste, aber erst im ersten noch offenen Teil; erst wenn der ganz gedeckt ist, im zweiten.
Dann gilt für die Knoten exakt N_erst + S_erst · N_zweit (N = Knoten des Teils allein, S = seine Lösungszahl)."""

from __future__ import annotations

from typing import Sequence

from itw_core import Problem, Result, choose_smallest, item_mask, solve


def summe(a: Problem, b: Problem) -> tuple[Problem, tuple[int, ...], tuple[int, ...]]:
    """Direkte Summe ohne gemeinsame Items. Nummern: primäre von a, primäre von b, dann sekundäre von a und b; die Optionen
    von a zuerst. Gibt (Aufgabe, primäre Items von a, primäre Items von b)."""
    p_a, p_b = a.n_primary, b.n_primary
    s_a = a.n_items - p_a

    def nummer_a(i):
        return i if i < p_a else p_a + p_b + (i - p_a)

    def nummer_b(i):
        return p_a + i if i < p_b else p_a + p_b + s_a + (i - p_b)

    namen = [""] * (a.n_items + b.n_items)
    for i, name in enumerate(a.items):
        namen[nummer_a(i)] = "A:" + name
    for i, name in enumerate(b.items):
        namen[nummer_b(i)] = "B:" + name
    optionen = tuple(tuple(nummer_a(i) for i in o) for o in a.options) + tuple(tuple(nummer_b(i) for i in o) for o in b.options)
    problem = Problem(tuple(namen), p_a + p_b, optionen)
    return problem, tuple(range(p_a)), tuple(range(p_a, p_a + p_b))


def block_regel(bloecke: Sequence[Sequence[int]]):
    """Wahlregel für `itw_core.solve`: die kürzeste Liste unter den offenen Items des ersten Blocks, der noch offene hat."""
    masken = [item_mask(b) for b in bloecke]

    def regel(masks, state, allowed):
        for m in masken:
            if allowed & m:
                return choose_smallest(masks, state, allowed & m)
        return choose_smallest(masks, state, allowed)

    return regel


def blockweise(problem: Problem, bloecke: Sequence[Sequence[int]], node_budget: int | None = None) -> Result:
    return solve(problem, rule=block_regel(bloecke), node_budget=node_budget)


def blockformel(knoten_erst: int, loesungen_erst: int, knoten_zweit: int) -> int:
    """N_erst + S_erst · N_zweit."""
    return knoten_erst + loesungen_erst * knoten_zweit
