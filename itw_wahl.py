"""Die Wahl des nächsten Items, zerlegt in ihre Einheiten (nur Standardbibliothek und `itw_core`).

Die Wahl hat drei Rollen, jede mit eigener Menge von Items:

1. **leer**: vor der Wahl auf eine leere Liste prüfen (eine Sackgasse sofort sehen),
2. **Einer**: eine Liste mit genau einer Option sofort nehmen (erzwungener Zug),
3. **verzweigen**: unter welchen Items gewählt wird, wenn nichts erzwungen ist (Regel: feste Folge, kleinste Liste, zufällig).

**Gelesen** ist die Zahl der Listenlängen, die die Wahl ansieht. Die feste Folge und die Zufallswahl ohne Prüfungen sehen vor
der Wahl keine Länge an und zählen deshalb 0 (die eine Länge, an der die Suche danach den Abbruch prüft, ist nicht mitgezählt).
Mengen sind Bitmasken über Item-Nummern."""

from __future__ import annotations

from typing import NamedTuple, Sequence

from itw_core import Masks, Problem, State, item_mask, list_length, open_items

REGELN = ("fest", "kleinste", "zufall")
GLEICHSTAENDE = ("klein", "gross", "zufall")


class Rollen(NamedTuple):
    """Die drei Item-Mengen als Bitmasken; eine leere Menge (0) schaltet die Rolle ab."""

    zweig: int
    leer: int
    eins: int


def rollen_aus_mengen(zweig: Sequence[int], leer: Sequence[int], eins: Sequence[int]) -> Rollen:
    return Rollen(item_mask(zweig), item_mask(leer), item_mask(eins))


class Wahl(NamedTuple):
    item: int | None     # None: keines der wählbaren Items ist offen
    laenge: int          # Länge seiner Liste (0 bei `item = None`)
    grund: str           # "leer", "einer", "kleinste", "nummer", "zufall" oder "keine"
    gelesen: int         # angesehene Listenlängen


def laengen(masks: Masks, state: State, items: int, stopp_bei_null: int = 0, stopp_bei_eins: int = 0) -> list[tuple[int, int]]:
    """Die (Item, Listenlänge) der offenen Items aus der Menge `items` in Nummernfolge. Die Aufzählung endet früh bei der ersten
    Länge 0 eines Items aus `stopp_bei_null` oder bei der ersten Länge 1 eines Items aus `stopp_bei_eins`."""
    lists, active = masks.lists, state.active
    offen = items & ~state.covered
    paare = []
    while offen:
        low = offen & -offen
        offen ^= low
        i = low.bit_length() - 1
        n = (lists[i] & active).bit_count()
        paare.append((i, n))
        if (not n and stopp_bei_null & low) or (n == 1 and stopp_bei_eins & low):
            break
    return paare


def leere_liste(paare: Sequence[tuple[int, int]], menge: int) -> int | None:
    """Das erste Item aus `menge`, dessen Liste leer ist (oder None)."""
    for i, n in paare:
        if not n and menge >> i & 1:
            return i
    return None


def gleichstand_wahl(kandidaten: Sequence[int], gleichstand: str = "klein", rng=None) -> int:
    """Unter gleichwertigen Items: kleinste Nummer, größte Nummer oder zufällig (`rng` braucht `below`)."""
    if gleichstand == "klein":
        return kandidaten[0]
    if gleichstand == "gross":
        return kandidaten[-1]
    if gleichstand == "zufall":
        return kandidaten[0] if len(kandidaten) == 1 else kandidaten[rng.below(len(kandidaten))]
    raise ValueError(f"unbekannter Gleichstand {gleichstand}")


def einer_item(paare: Sequence[tuple[int, int]], menge: int, gleichstand: str = "klein", rng=None) -> int | None:
    """Ein Item aus `menge` mit genau einer Option (bei mehreren nach `gleichstand`), oder None."""
    if gleichstand == "klein":
        for i, n in paare:
            if n == 1 and menge >> i & 1:
                return i
        return None
    kandidaten = [i for i, n in paare if n == 1 and menge >> i & 1]
    return gleichstand_wahl(kandidaten, gleichstand, rng) if kandidaten else None


def verzweigungs_item(paare: Sequence[tuple[int, int]], menge: int, regel: str = "kleinste", gleichstand: str = "klein",
                      rng=None) -> tuple[int, int] | None:
    """Das Item, nach dem verzweigt wird: aus den angesehenen Paaren der Menge `menge`. "fest": das erste, "kleinste": das mit der
    kürzesten Liste (Gleichstand nach `gleichstand`), "zufall": ein beliebiges. None, wenn kein Item der Menge dabei ist."""
    kandidaten = [(i, n) for i, n in paare if menge >> i & 1]
    if not kandidaten:
        return None
    if regel == "fest":
        return kandidaten[0]
    if regel == "zufall":
        return kandidaten[rng.below(len(kandidaten))]
    if regel != "kleinste":
        raise ValueError(f"unbekannte Regel {regel}")
    kuerzeste = min(n for _, n in kandidaten)
    item = gleichstand_wahl([i for i, n in kandidaten if n == kuerzeste], gleichstand, rng)
    return item, kuerzeste


GRUND_DER_REGEL = {"fest": "nummer", "kleinste": "kleinste", "zufall": "zufall"}


def waehle(masks: Masks, state: State, rollen: Rollen, regel: str = "kleinste", gleichstand: str = "klein", rng=None,
           einer_gleichstand: str | None = None) -> Wahl:
    """Setzt die Einheiten zusammen: Längen ansehen, leere Liste, Einer, sonst die Regel. Ohne Prüfungen (leer und Einer leer) und
    ohne "kleinste" wird nur das gewählte Item bestimmt, ohne vorher Längen anzusehen. Der Gleichstand gilt auch zwischen
    mehreren Einer-Listen (`einer_gleichstand` kann davon abweichen)."""
    offen = open_items(masks, state)
    if regel != "kleinste" and not rollen.leer and not rollen.eins:
        erlaubt = rollen.zweig & offen
        if not erlaubt:
            return Wahl(None, 0, "keine", 0)
        if regel == "fest":
            item = (erlaubt & -erlaubt).bit_length() - 1
        else:
            nummern = [i for i in range(erlaubt.bit_length()) if erlaubt >> i & 1]
            item = nummern[rng.below(len(nummern))]
        return Wahl(item, list_length(masks, state, item), GRUND_DER_REGEL[regel], 0)
    sichtbar = (rollen.zweig | rollen.leer | rollen.eins) & offen
    paare = laengen(masks, state, sichtbar, stopp_bei_null=rollen.leer, stopp_bei_eins=0 if rollen.leer else rollen.eins)
    gelesen = len(paare)
    leer = leere_liste(paare, rollen.leer)
    if leer is not None:
        return Wahl(leer, 0, "leer", gelesen)
    eins = einer_item(paare, rollen.eins, einer_gleichstand or gleichstand, rng)
    if eins is not None:
        return Wahl(eins, 1, "einer", gelesen)
    gewaehlt = verzweigungs_item(paare, rollen.zweig, regel, gleichstand, rng)
    if gewaehlt is None:
        return Wahl(None, 0, "keine", gelesen)
    return Wahl(gewaehlt[0], gewaehlt[1], GRUND_DER_REGEL[regel], gelesen)


# -------------------------------------------------------------------------------------------------------- Voraussetzung

def klassen_sind_gleichwertig(problem: Problem, klassen: dict[str, Sequence[int]]) -> bool:
    """Teilen die Klassen die primären Items so auf, dass jede Option aus jeder Klasse gleich viele Items nimmt (je Klasse c
    genau a_c) und |Klasse c| / a_c für alle Klassen gleich ist? Dann hat jede Lösung gleich viele Optionen."""
    alle = [i for menge in klassen.values() for i in menge]
    if not klassen or sorted(alle) != list(range(problem.n_primary)):
        return False
    anteile = {}
    for name, menge in klassen.items():
        menge = set(menge)
        zahlen = {sum(1 for i in option if i in menge) for option in problem.options}
        if len(zahlen) != 1:
            return False
        a = zahlen.pop()
        if a == 0 or len(menge) % a:
            return False
        anteile[name] = len(menge) // a
    return len(set(anteile.values())) == 1


def pruefe_voraussetzung(problem: Problem, menge: Sequence[int], klassen: dict[str, Sequence[int]] | None = None) -> bool:
    """Darf nur nach den Items in `menge` verzweigt werden? Nötig ist: Sind sie alle gedeckt, sind alle primären gedeckt.
    Geprüft wird ein hinreichendes Kriterium: `menge` enthält alle primären Items, oder eine ganze Klasse aus gleichwertigen
    Klassen (dann deckt sie |Klasse| / a_c Optionen, und diese decken disjunkt jede andere Klasse ganz).
    Falsch heißt nur: dieses Kriterium sichert nichts."""
    menge = set(menge)
    if set(range(problem.n_primary)) <= menge:
        return True
    if not klassen or not klassen_sind_gleichwertig(problem, klassen):
        return False
    return any(set(klasse) <= menge for klasse in klassen.values())
