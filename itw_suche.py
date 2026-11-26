"""Algorithmus X mit zerlegter Wahl: die Rekursion setzt nur die Einheiten aus `itw_core` und `itw_wahl` zusammen.

`itw_core.solve` kennt eine Verzweigungsmenge, aber keine getrennten Mengen für die Prüfung auf leere Listen und für Einer;
deshalb steht die Suche hier. Zähleinheit **Knoten** = gesetzte Optionen ohne die Wurzel; Optionen in Nummernfolge."""

from __future__ import annotations

from dataclasses import dataclass

from itw_core import (BRANCH, DEAD, FORCED, SOLUTION, Counter, Frame, Masks, Problem, Stop, apply_option, build_masks,
                      candidates, classify, is_solved, root_state)
from itw_rng import SplitMix64
from itw_wahl import Rollen, waehle

# Die Leiter: jede Stufe prüft alle primären Items.
STUFEN = ("fest", "fest+leer", "fest+leer+einer", "kleinste")


def stufe_einstellung(masks: Masks, stufe: str) -> tuple[Rollen, str]:
    """(Rollen, Regel) einer Stufe der Leiter."""
    alle = masks.primary
    if stufe == "fest":
        return Rollen(alle, 0, 0), "fest"
    if stufe == "fest+leer":
        return Rollen(alle, alle, 0), "fest"
    if stufe == "fest+leer+einer":
        return Rollen(alle, alle, alle), "fest"
    if stufe == "kleinste":
        return Rollen(alle, alle, alle), "kleinste"
    raise ValueError(f"unbekannte Stufe {stufe}")


@dataclass(frozen=True)
class Ergebnis:
    nodes: int
    solutions: int
    gelesen: int                          # angesehene Listenlängen
    aborted: bool                         # Knotenbudget erreicht: alle Zahlen sind dann Untergrenzen
    dead_ends: int
    forced: int
    branchings: int
    first_solution_nodes: int | None
    found: tuple[tuple[int, ...], ...]


@dataclass(frozen=True)
class WahlFrame(Frame):
    """Ein besuchter Zustand mit dem Grund seiner Wahl (siehe `itw_wahl.Wahl`)."""

    grund: str


@dataclass(frozen=True)
class Aufzeichnung:
    frames: tuple[WahlFrame, ...]
    truncated: bool


def suche(problem: Problem, rollen: Rollen | None = None, regel: str = "kleinste", gleichstand: str = "klein", seed: int = 0,
          node_budget: int | None = None, first_only: bool = False, store_limit: int | None = 0,
          aufzeichnen: list | None = None, max_frames: int = 2000, einer_gleichstand: str | None = None) -> Ergebnis:
    """Algorithmus X mit der Wahl `waehle(rollen, regel, gleichstand)`; `rollen=None` heißt: alle primären Items in allen Rollen.
    `seed` speist die Zufallswahlen (SplitMix64). Ist `aufzeichnen` eine Liste, bekommt sie je Zustand einen `WahlFrame`."""
    masks = build_masks(problem)
    if rollen is None:
        rollen = Rollen(masks.primary, masks.primary, masks.primary)
    rng = SplitMix64(seed)
    counter = Counter(node_budget, first_only, store_limit)
    chosen: list[int] = []
    gelesen = 0

    def visit(state, parent, via) -> None:
        nonlocal gelesen
        if aufzeichnen is not None and len(aufzeichnen) >= max_frames:
            raise Stop
        if is_solved(masks, state):
            if aufzeichnen is not None:
                aufzeichnen.append(WahlFrame(len(aufzeichnen) + 1, parent, via, tuple(chosen), state, None, None, SOLUTION, (), ""))
            counter.solution(chosen)
            return
        wahl = waehle(masks, state, rollen, regel, gleichstand, rng, einer_gleichstand)
        gelesen += wahl.gelesen
        laenge = wahl.laenge
        counter.state(laenge)
        options = candidates(masks, state, wahl.item) if laenge else ()
        number = None
        if aufzeichnen is not None:
            number = len(aufzeichnen) + 1
            aufzeichnen.append(WahlFrame(number, parent, via, tuple(chosen), state, wahl.item, laenge, classify(laenge), options,
                                         wahl.grund))
        for option in options:
            counter.node(len(chosen) + 1)
            chosen.append(option)
            visit(apply_option(masks, state, option), number, option)
            chosen.pop()

    try:
        visit(root_state(masks), None, None)
    except Stop:
        pass
    r = counter.result()
    return Ergebnis(r.nodes, r.solutions, gelesen, r.aborted, r.dead_ends, r.forced, r.branchings, r.first_solution_nodes,
                    r.found)


def leiter_lauf(problem: Problem, stufe: str, node_budget: int | None = None, **kwargs) -> Ergebnis:
    """Eine Stufe der Leiter (siehe `STUFEN`)."""
    rollen, regel = stufe_einstellung(build_masks(problem), stufe)
    return suche(problem, rollen, regel, node_budget=node_budget, **kwargs)


def aufzeichnung(problem: Problem, stufe: str, max_frames: int = 2000) -> Aufzeichnung:
    """Alle Zustände einer Stufe in Besuchsreihenfolge (nur für kleine Aufgaben)."""
    frames: list[WahlFrame] = []
    rollen, regel = stufe_einstellung(build_masks(problem), stufe)
    r = suche(problem, rollen, regel, aufzeichnen=frames, max_frames=max_frames, store_limit=None)
    truncated = len(frames) >= max_frames and r.nodes + 1 > len(frames)
    return Aufzeichnung(tuple(frames), truncated)


__all__ = ["STUFEN", "Ergebnis", "WahlFrame", "Aufzeichnung", "suche", "leiter_lauf", "aufzeichnung", "stufe_einstellung",
           "BRANCH", "DEAD", "FORCED", "SOLUTION"]
