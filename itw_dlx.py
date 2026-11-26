"""Was die Wahl kostet: Dancing Links (aus `itw_links`) mit vier Varianten, das Item zu wählen, und zwei Zählern.

**Aushängungen** (Knuths „Updates“): je aus einer Item-Liste entfernter Eintrag 1, je zugedecktes Item 1.
**Gelesen**: Listenlängen, die die Wahl ansieht (ein Item, eine Länge). Die feste Folge sieht keine an.

Varianten: ``fest`` (erstes offenes Item), ``kleinste`` (kürzeste Liste, ganze Kopfzeile lesen), ``ab0`` (dazu bei der ersten
leeren Liste aufhören) und ``ab1`` (zusätzlich bei der ersten Liste mit höchstens einer Option aufhören und sie nehmen)."""

from __future__ import annotations

from itw_core import Problem
from itw_links import ROOT, LinksMatrix, search

VARIANTEN = ("fest", "kleinste", "ab0", "ab1")


class ZaehlMatrix(LinksMatrix):
    """Die verkettete Matrix mit austauschbarer Wahl."""

    def __init__(self, problem: Problem, variante: str = "kleinste"):
        if variante not in VARIANTEN:
            raise ValueError(f"unbekannte Variante {variante}")
        super().__init__(problem)
        self.variante = variante

    def choose(self) -> int:
        if self.variante == "fest":
            return self.right[ROOT] - 1
        if self.variante == "kleinste":
            return super().choose()      # liest die ganze Kopfzeile
        return self._waehle_mit_abbruch(self.variante == "ab1")

    def _waehle_mit_abbruch(self, ab_eins: bool) -> int:
        """Wie die ganze Kopfzeile, aber Abbruch bei Länge 0, bei `ab_eins` schon bei der ersten Länge höchstens 1."""
        best, best_length = -1, None
        h = self.right[ROOT]
        while h != ROOT:
            self.lengths_read += 1
            n = self.length[h]
            if best_length is None or n < best_length:
                best, best_length = h, n
                if not n:
                    break
            if ab_eins and n <= 1:
                best = h
                break
            h = self.right[h]
        return best - 1


def messe(problem: Problem, variante: str, node_budget: int | None = None) -> dict:
    """Vollständige Suche mit einer Variante: Knoten, Aushängungen, gelesene Längen, Lösungen, Abbruch."""
    matrix = ZaehlMatrix(problem, variante)
    r = search(matrix, node_budget=node_budget)
    return {"knoten": r.nodes, "updates": matrix.updates, "gelesen": matrix.lengths_read, "loesungen": r.solutions,
            "abbruch": r.aborted}


def kosten(problem: Problem, node_budget: int | None = None) -> dict:
    return {v: messe(problem, v, node_budget) for v in VARIANTEN}


def break_even(updates_fest: int, updates: int, gelesen: int) -> float | None:
    """c*: So viele Aushängungen dürfte eine gelesene Länge kosten, bis die feste Folge bei „Aushängungen + c · gelesen“
    gleichzieht. None, wenn nichts gelesen wurde oder die Variante nicht weniger aushängt als die feste Folge."""
    if gelesen <= 0 or updates_fest <= updates:
        return None
    return (updates_fest - updates) / gelesen
