# Kopie von axu_links.py aus https://github.com/sebastian-hanisch/algorithmus-x-demo (Stand 2026-11-25).
# Geändert sind nur die Importzeilen (axu_ -> itw_); Namen mit axu_ im Text meinen die Quelle.
# Eigene Erweiterungen stehen in eigenen Modulen; tests/test_kopie.py vergleicht diese Datei mit der Quelle.
"""Algorithmus X mit Dancing Links: je Item eine doppelt verkettete Liste seiner Optionen (nur Standardbibliothek).

Zurücknehmen braucht nur den ausgehängten Eintrag, weil er seine alten Nachbarn behält (Knuth 2000, die Idee stammt nach
Knuth von Hitotumatu und Noshita 1979). Gleiche Suche wie `axu_core.solve` mit der Standardregel; gezählt werden zusätzlich
die **Aushängungen** (Knuths „Updates“): je aus einer Item-Liste entfernter Eintrag 1, je zugedecktes Item (Kopf) 1.

Aufbau: Knoten 0 ist die Wurzel, die Knoten 1 bis n sind die Köpfe der Items 0 bis n-1 (Kopf von Item i = i + 1), danach folgt je
Option ein Knoten pro Item. Nur die Köpfe der primären Items hängen in der Kopfzeile an der Wurzel.

Die vier Elementarschritte sind eigene Funktionen auf Listen, damit ein Test die Zugriffe an zählenden Listen nachprüft
(siehe `axu_zugriffe`)."""

from __future__ import annotations

from itw_core import Counter, Problem, Result, Stop

ROOT = 0


def unlink_node(x, item, up, down, length) -> None:
    """Eintrag x aus der Liste seines Items aushängen; up[x] und down[x] bleiben stehen."""
    k = item[x]
    u = up[x]
    d = down[x]
    down[u] = d
    up[d] = u
    s = length[k]
    length[k] = s - 1


def relink_node(x, item, up, down, length) -> None:
    """Eintrag x wieder einhängen, allein aus den stehen gebliebenen Verweisen."""
    k = item[x]
    u = up[x]
    d = down[x]
    down[u] = x
    up[d] = x
    s = length[k]
    length[k] = s + 1


def unlink_header(c, left, right) -> None:
    """Kopf c aus der Kopfzeile aushängen."""
    before = left[c]
    after = right[c]
    right[before] = after
    left[after] = before


def relink_header(c, left, right) -> None:
    before = left[c]
    after = right[c]
    right[before] = c
    left[after] = c


class LinksMatrix:
    """Die verkettete Matrix mit Zählern für Ereignisse (daraus folgen die Zugriffe beider Zählmodelle)."""

    def __init__(self, problem: Problem):
        self.problem = problem
        n = problem.n_items
        size = 1 + n + sum(len(o) for o in problem.options)
        self.left = list(range(size))
        self.right = list(range(size))
        self.up = list(range(size))
        self.down = list(range(size))
        self.item = list(range(size))     # Knoten -> Kopfknoten seines Items
        self.option = [-1] * size         # Knoten -> Optionsnummer (Köpfe: -1)
        self.length = [0] * size          # nur für Köpfe benutzt
        for i in range(problem.n_primary):                      # primäre Köpfe in Item-Folge an die Wurzel
            h = i + 1
            last = self.left[ROOT]
            self.left[h], self.right[h] = last, ROOT
            self.right[last] = h
            self.left[ROOT] = h
        x = n + 1
        for o, items in enumerate(problem.options):
            first = x
            for i in items:
                h = i + 1
                self.item[x] = h
                self.option[x] = o
                bottom = self.up[h]
                self.up[x], self.down[x] = bottom, h
                self.down[bottom] = x
                self.up[h] = x
                self.length[h] += 1
                x += 1
            for k in range(first, x):
                self.right[k] = first if k == x - 1 else k + 1
                self.left[k] = x - 1 if k == first else k - 1
        self.removed = 0          # ausgehängte Einträge
        self.rows = 0             # besuchte Zeilen beim Zudecken
        self.headers = 0          # ausgehängte bzw. „zugedeckte“ Köpfe
        self.lengths_read = 0     # Listenlängen, die die Wahlregel ansieht

    @property
    def updates(self) -> int:
        """Aushängungen: entfernte Einträge plus zugedeckte Köpfe."""
        return self.removed + self.headers

    def cover(self, i: int) -> None:
        """Item i zudecken: Kopf aushängen, aus jeder Option seiner Liste die anderen Einträge aushängen."""
        c = i + 1
        unlink_header(c, self.left, self.right)
        self.headers += 1
        r = self.down[c]
        while r != c:
            self.rows += 1
            j = self.right[r]
            while j != r:
                unlink_node(j, self.item, self.up, self.down, self.length)
                self.removed += 1
                j = self.right[j]
            r = self.down[r]

    def uncover(self, i: int) -> None:
        """Genau das Gegenstück zu `cover`, in umgekehrter Folge."""
        c = i + 1
        r = self.up[c]
        while r != c:
            j = self.left[r]
            while j != r:
                relink_node(j, self.item, self.up, self.down, self.length)
                j = self.left[j]
            r = self.up[r]
        relink_header(c, self.left, self.right)

    def open_items(self) -> list[int]:
        """Die noch nicht zugedeckten primären Items in Kopfzeilen-Folge."""
        out = []
        h = self.right[ROOT]
        while h != ROOT:
            out.append(h - 1)
            h = self.right[h]
        return out

    def list_of(self, i: int) -> tuple[int, ...]:
        """Die Optionen in der Liste von Item i, in Listenfolge."""
        out = []
        x = self.down[i + 1]
        while x != i + 1:
            out.append(self.option[x])
            x = self.down[x]
        return tuple(out)

    def lists(self) -> dict[int, tuple[int, ...]]:
        return {i: self.list_of(i) for i in range(self.problem.n_items)}

    def choose(self) -> int:
        """Standardregel: kleinste Liste in der Kopfzeile, bei Gleichstand der erste Kopf (kleinste Nummer).
        Liest die ganze Kopfzeile, ohne bei Länge 0 abzubrechen."""
        best = self.right[ROOT]
        self.lengths_read += 1
        h = self.right[best]
        while h != ROOT:
            self.lengths_read += 1
            if self.length[h] < self.length[best]:
                best = h
            h = self.right[h]
        return best - 1


def search(matrix: LinksMatrix, first_only: bool = False, node_budget: int | None = None, observer=None) -> Result:
    """Vollständige Suche; deckt das gewählte Item einmal je Verzweigung zu und je Option nur die übrigen.
    `observer(ereignis, nummer)` wird gerufen nach jedem Zudecken ("cover", Item) und Zurückdecken ("uncover"), beim Setzen
    ("set", Option), nach dem Zudecken aller ihrer Items ("covered", Option) und nach ihrer Rücknahme ("unset", Option)."""
    counter = Counter(node_budget, first_only, 0 if not first_only else 1)
    chosen: list[int] = []
    note = observer or (lambda *_: None)

    def visit() -> None:
        if matrix.right[ROOT] == ROOT:
            counter.solution(chosen)
            return
        c = matrix.choose()
        counter.state(matrix.length[c + 1])
        if not matrix.length[c + 1]:
            return
        matrix.cover(c)
        note("cover", c)
        x = matrix.down[c + 1]
        while x != c + 1:
            counter.node(len(chosen) + 1)
            chosen.append(matrix.option[x])
            note("set", matrix.option[x])
            j = matrix.right[x]
            while j != x:
                matrix.cover(matrix.item[j] - 1)
                note("cover", matrix.item[j] - 1)
                j = matrix.right[j]
            note("covered", matrix.option[x])
            visit()
            j = matrix.left[x]
            while j != x:
                matrix.uncover(matrix.item[j] - 1)
                note("uncover", matrix.item[j] - 1)
                j = matrix.left[j]
            chosen.pop()
            note("unset", matrix.option[x])
            x = matrix.down[x]
        matrix.uncover(c)
        note("uncover", c)

    try:
        visit()
    except Stop:
        pass
    return counter.result()
