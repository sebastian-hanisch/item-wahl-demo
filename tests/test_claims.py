"""Die Zahlen des README. Was schnell genug ist, wird neu gerechnet und zugleich gegen die eingefrorene Datei geprüft; die
übrigen Werte stehen in `itw_messungen.json`, die `python tools/itw_make_messungen.py --check` neu rechnet.

Alle Zählungen sind ganzzahlig (SplitMix64, keine Zeiten) und deshalb exakt prüfbar."""

import json
from pathlib import Path
from statistics import median

import pytest

import itw_aufgaben as A
import itw_constants as C
import itw_evaluation as E
import itw_laeufe as L
from conftest import brute_force
from itw_core import solve
from itw_suche import STUFEN, aufzeichnung, leiter_lauf, suche
from itw_sudoku import ziffern_zuerst

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
D = json.loads(C.MESSUNGEN_PATH.read_text(encoding="utf-8"))


def _im_readme(*stellen):
    for s in stellen:
        assert s in README, s


def _knoten(leiter):
    return [leiter[s]["knoten"] for s in STUFEN]


# ------------------------------------------------------------------------------------------------ Handrechnung

def test_handrechnung():
    p = A.handmatrix().problem
    assert brute_force(p) == {frozenset({1, 5})} and 2 ** p.n_options == 256
    assert [leiter_lauf(p, s).nodes for s in STUFEN] == [6, 5, 4, 3]
    spur = {s: [f.via for f in aufzeichnung(p, s).frames if f.via is not None] for s in STUFEN}
    assert spur["fest"] == [0, 1, 4, 5, 2, 3]
    assert spur["fest+leer"] == [0, 1, 4, 5, 2]
    assert spur["fest+leer+einer"] == [0, 1, 5, 2]
    assert spur["kleinste"] == [1, 5, 7]
    frames = aufzeichnung(p, "kleinste").frames
    assert p.items[frames[0].item] == "e" and p.items[frames[1].item] == "f" and frames[1].grund == "einer"
    assert frames[-1].kind == "dead" and p.items[frames[-1].item] == "a"
    _im_readme("setzen 6, 5, 4 und 3 Optionen", "O1, O2, O5, O6, O3, O4", "die Optionen O2 und O6", "256 Teilmengen")


def test_ring_und_dreieck_von_hand():
    assert L.teil_allein("ring") == {"knoten": 4, "loesungen": 2}
    assert L.teil_allein("dreieck") == {"knoten": 2, "loesungen": 0}
    e = L.fokus("ring", "dreieck")
    assert e["laeufe"]["kleinste A"]["knoten"] == 8 == 4 + 2 * 2 and e["laeufe"]["kleinste B"]["knoten"] == 2
    _im_readme("(2 Lösungen, 4 Knoten)", "A zuerst nummeriert 8 = 4 + 2 · 2 Knoten, B zuerst 2")


def test_voraussetzung_sechs_damen():
    p = A.aufgabe("q6").problem
    from itw_wahl import Rollen
    alle = (1 << p.n_primary) - 1
    assert suche(p, Rollen(0b111, alle, alle)).solutions == 2 and suche(p).solutions == 4
    _im_readme("findet 2 statt 4 Lösungen")


# ------------------------------------------------------------------------------------------------ Leiter

LEITER_TABELLE = {
    "q8": [2056, 1584, 1338, 1198], "q10": [35538, 25328, 19488, 16447], "q12": [856188, 571178, 425895, 327812],
    "p320": [39046, 37304, 36928, 21802], "p415": [834419, 708910, 673437, 380445],
    "p512": [3791680, 2690518, 2428792, 871975],
}
TEILER = {"q8": (1.54, 1.12), "q10": (1.82, 1.18), "q12": (2.01, 1.30), "p320": (1.06, 1.69), "p415": (1.24, 1.77),
          "p512": (1.56, 2.79)}


@pytest.mark.parametrize("key", LEITER_TABELLE)
def test_leiter_tabelle(key):
    assert _knoten(D["leiter"][key]) == LEITER_TABELLE[key]
    f = E.stufen_faktoren(D["leiter"][key])
    assert (round(f["pruefungen"], 2), round(f["letzte"], 2)) == TEILER[key]
    _im_readme(" | ".join(E.fmt_int(n) for n in LEITER_TABELLE[key]) + " | "
               + " | ".join(E.fmt_dec(x) for x in TEILER[key]))


@pytest.mark.parametrize("key", ["q8", "q9", "q10", "p320"])
def test_leiter_live_wie_eingefroren(key):
    assert L.leiter(A.aufgabe(key).problem) == D["leiter"][key]


def test_sechs_mal_zehn_nur_enden():
    p610 = D["leiter"]["p610"]
    assert (p610["fest"]["knoten"], p610["kleinste"]["knoten"]) == (11892061, 1625066)
    assert set(p610) == {"fest", "kleinste"}
    _im_readme("11 892 061 gegen 1 625 066 Knoten (7,32)")


def test_neun_aufgaben_und_die_einstiegsdemo():
    f = E.faktoren_fest_kleinste(D["leiter"])
    assert len(f) == 9 and E.fmt_dec(min(f.values())) == "1,72" and E.fmt_dec(max(f.values())) == "7,32"
    _im_readme("1,72- bis 7,32-Fache", "1,00- bis 2,16-Fache", "neun Aufgaben")
    # Dieselben Aufgaben zählt die Einstiegsdemo als Auswahlen samt der leeren (Knoten + 1): 8 und 10 Damen und das 3×20
    for key, fest, kleinste in (("q8", 2057, 1199), ("q9", 8394, 4663), ("q10", 35539, 16448), ("p320", 39047, 21803)):
        assert (D["leiter"][key]["fest"]["knoten"] + 1, D["leiter"][key]["kleinste"]["knoten"] + 1) == (fest, kleinste)


def test_einstiegsdemo_nennt_dieselben_zahlen_falls_vorhanden():
    quelle = ROOT.parent / "algorithmus-x-demo" / "README.md"
    if not quelle.exists():
        pytest.skip("algorithmus-x-demo liegt nicht neben diesem Repo")
    text = quelle.read_text(encoding="utf-8")
    assert "1,00- bis 2,16-Fache" in text and "18 Aufgaben" in text
    for zeile in ("| 2 057 | 1 199 |", "| 8 394 | 4 663 |", "| 35 539 | 16 448 |", "| 39 047 | 21 803 |"):
        assert zeile in text, zeile


# ------------------------------------------------------------------------------------------------ Sudoku

@pytest.fixture(scope="module")
def raetsel_live():
    """Die 40 Rätsel neu erzeugt: Rollen und die beiden schnellen Leiterstufen."""
    out = {}
    for seed in L.SUDOKU_SEEDS:
        r = L.sudoku(seed)
        zellen = tuple(range(r.n_zellen))
        out[str(seed)] = {"vorgaben": r.vorgaben, "zellen": r.n_zellen,
                          "rollen": L.rollen_tabelle(r.problem, zellen, ("EEE", "EAE", "EEA", "EAA", "AAA")),
                          "leiter": {s: L.lauf_dict(leiter_lauf(r.problem, s)) for s in ("fest+leer+einer", "kleinste")}}
    return out


@pytest.fixture(scope="module")
def raetsel_live_ziffern():
    """Dieselben 40 Rätsel mit den Ziffern-Items zuerst (Zellen zuletzt), neu gerechnet."""
    out = {}
    for seed in L.SUDOKU_SEEDS:
        r = ziffern_zuerst(L.sudoku(seed))
        zellen = r.klassen["Zellen"]
        assert zellen == tuple(range(r.problem.n_items - r.n_zellen, r.problem.n_items))
        out[str(seed)] = {"vorgaben": r.vorgaben, "zellen": r.n_zellen,
                          "rollen": L.rollen_tabelle(r.problem, zellen, ("EEE", "EAE", "EEA", "EAA", "AAE", "AAA")),
                          "leiter": {s: L.lauf_dict(leiter_lauf(r.problem, s)) for s in ("fest+leer+einer", "kleinste")}}
    return out


def test_sudoku_ziffern_zuerst_live_wie_eingefroren(raetsel_live_ziffern):
    assert set(raetsel_live_ziffern) == set(D["sudoku_ziffern_zuerst"])
    for seed, e in raetsel_live_ziffern.items():
        f = D["sudoku_ziffern_zuerst"][seed]
        assert (e["vorgaben"], e["zellen"]) == (f["vorgaben"], f["zellen"])
        assert e["rollen"] == {k: f["rollen"][k] for k in e["rollen"]}
        assert e["leiter"] == {k: f["leiter"][k] for k in e["leiter"]}


def test_sudoku_ziffern_zuerst_leiter_mediane(raetsel_live, raetsel_live_ziffern):
    eintraege = list(D["sudoku_ziffern_zuerst"].values())
    m = E.sudoku_mediane(eintraege)
    assert [m[s]["median"] for s in STUFEN] == [94865, 7637.5, 79.5, 75.5]
    assert m["fest"]["abbrueche"] == 19 and all(m[s]["abbrueche"] == 0 for s in STUFEN[1:])
    assert m["fest+leer+einer"]["ohne_verzweigung"] == m["kleinste"]["ohne_verzweigung"] == 12
    assert round(79.5 / 75.5, 2) == 1.05
    gleich = sum(raetsel_live[s]["leiter"]["fest+leer+einer"]["knoten"]
                 == raetsel_live_ziffern[s]["leiter"]["fest+leer+einer"]["knoten"] for s in raetsel_live)
    assert gleich == 14
    _im_readme("| Sudoku, Ziffern zuerst, Median über 40 | 94 865 | 7 637,5 | 79,5 | 75,5 | – | 1,05 (Mediane) |",
               "Mit den Ziffern-Items zuerst sind es 19 Abbrüche", "74,5 mit den Zellen zuerst, 79,5 mit den Ziffern-Items zuerst",
               "gleich viele Knoten in beiden nur in 14 von 40", "in beiden Nummerierungen je 12 von 40",
               "mit den Ziffern-Items zuerst und den Zellen zuletzt sind es 79,5 und 75,5")


def test_sudoku_rollen_mit_den_ziffern_zuerst(raetsel_live, raetsel_live_ziffern):
    eintraege = list(raetsel_live_ziffern.values())
    v = {k: E.sudoku_rollen_vergleich(eintraege, k) for k in ("EEE", "EAE", "EEA", "EAA", "AAE", "AAA")}
    assert [v[k]["median"] for k in ("EEE", "EAE", "EEA", "EAA", "AAA")] == [381.5, 244.5, 79, 69, 75.5]
    assert (v["EAA"]["gleich"], v["EAA"]["weniger"], v["EAA"]["mehr"]) == (17, 15, 8)
    assert (round(v["EAA"]["verhaeltnis_median"], 2), round(v["EAA"]["verhaeltnis_min"], 2),
            round(v["EAA"]["verhaeltnis_max"], 2)) == (1.00, 0.40, 1.37)
    assert (v["EEA"]["gleich"], v["EEA"]["weniger"], v["EEA"]["mehr"]) == (13, 10, 17)
    assert v["AAE"]["gleich"] == 18
    assert round(v["EEE"]["verhaeltnis_median"], 2) == 4.37 and round(v["EEE"]["verhaeltnis_max"], 1) == 23.9
    assert v["EEE"]["verhaeltnis_min"] >= 1
    # EEE: die Zellen behalten untereinander ihre Folge, also je Rätsel dieselbe Knotenzahl in beiden Nummerierungen
    assert all(raetsel_live[s]["rollen"]["EEE"] == raetsel_live_ziffern[s]["rollen"]["EEE"] for s in raetsel_live)
    # das Prüfen bei gleicher Verzweigungsmenge (nur Zellen): EEE gegen EAA, in beiden Nummerierungen
    for daten, faktor in ((raetsel_live, 5.06), (raetsel_live_ziffern, 5.10)):
        verhaeltnisse = [e["rollen"]["EEE"]["knoten"] / e["rollen"]["EAA"]["knoten"] for e in daten.values()]
        assert round(median(verhaeltnisse), 2) == faktor and round(max(verhaeltnisse), 1) == 20.6
        assert min(verhaeltnisse) >= 1
    _im_readme("| Sudoku, Ziffern zuerst, Median über 40 | 381,5 | 244,5 | 79 | 69 | 75,5 |",
               "mit den Ziffern-Items zuerst und den Zellen zuletzt aber nur in 17 von 40 "
               "(nur nach den Zellen: in 15 Rätseln weniger, in 8 mehr Knoten; Mediane 69 gegen 75,5",
               "das 5,06-Fache (Zellen zuerst) bzw. das 5,10-Fache (Ziffern zuerst)",
               "Spanne 0,40 bis 1,37", "größtes Verhältnis jeweils 20,6", "bzw. das 4,37-Fache (größtes 23,9)",
               "nur in 13 von 40 (in 10 weniger, in 17 mehr)", "mit den Ziffern-Items zuerst sind es 17 von 40")


def test_sudoku_live_wie_eingefroren(raetsel_live):
    for seed, e in raetsel_live.items():
        f = D["sudoku"][seed]
        assert (e["vorgaben"], e["zellen"]) == (f["vorgaben"], f["zellen"])
        assert e["rollen"] == {k: f["rollen"][k] for k in e["rollen"]}
        assert e["leiter"] == {k: f["leiter"][k] for k in e["leiter"]}


def test_sudoku_vorgaben_und_leiter_mediane():
    eintraege = list(D["sudoku"].values())
    vorgaben = [e["vorgaben"] for e in eintraege]
    assert (min(vorgaben), max(vorgaben), median(vorgaben)) == (22, 27, 24)
    m = E.sudoku_mediane(eintraege)
    assert [m[s]["median"] for s in STUFEN] == [97744, 7128.5, 74.5, 68.5]
    assert m["fest"]["abbrueche"] == 20 and all(m[s]["abbrueche"] == 0 for s in STUFEN[1:])
    assert m["fest+leer+einer"]["ohne_verzweigung"] == m["kleinste"]["ohne_verzweigung"] == 12
    assert round(74.5 / 68.5, 2) == 1.09
    _im_readme("22 bis 27 Vorgaben, Median 24", "97 744 (Untergrenze) | 7 128,5 | 74,5 | 68,5", "1,09 (Mediane)",
               "in 20 von 40 Rätseln", "je 12 von 40 Rätseln", "bei 74,5 Knoten, die volle Regel bei 68,5")


def test_sudoku_rollen(raetsel_live):
    eintraege = list(raetsel_live.values())
    v = {k: E.sudoku_rollen_vergleich(eintraege, k) for k in ("EEE", "EAE", "EEA", "EAA", "AAA")}
    assert [v[k]["median"] for k in v] == [381.5, 244.5, 71.5, 68.5, 68.5]
    assert v["EAA"]["gleich"] == 40
    assert round(v["EEE"]["verhaeltnis_median"], 2) == 5.06 and round(v["EEE"]["verhaeltnis_max"], 1) == 20.6
    assert v["EEE"]["verhaeltnis_min"] >= 1 and v["EEA"]["gleich"] == 21
    assert v["EEE"]["ohne_verzweigung"] == 1 and v["EAA"]["ohne_verzweigung"] == 12
    _im_readme("| Sudoku, Zellen zuerst, Median über 40 | 381,5 | 244,5 | 71,5 | 68,5 | 68,5 |",
               "Mit den Zellen zuerst nummeriert haben EAA und AAA in allen 40 Rätseln dieselbe Knotenzahl",
               "mit den Zellen zuerst nummeriert in 40 von 40 Rätseln dieselbe Knotenzahl",
               "das 5,06-Fache (größtes 20,6)", "EEE 381,5 → EEA 71,5", "→ EAE 244,5", "in 21 von 40 Rätseln")


# ------------------------------------------------------------------------------------------------ Rollen Damen, Pentomino

ROLLEN_TABELLE = {
    "q8": {"EEE": 1360, "EAE": 1234, "EAA": 1200, "AAA": 1198},
    "q12": {"EEE": 416828, "EAE": 368544, "EAA": 340547, "AAA": 327812},
    "p320": {"EEE": 27292, "EAE": 27252, "EEA": 27272, "EAA": 27202, "AAA": 21802},
    "p320g": {"EEE": 19527, "EAE": 18173, "EEA": 13055, "EAA": 12542, "AAA": 1258},
    "p415": {"EEE": 458066, "EAE": 451733, "EEA": 454874, "EAA": 448733, "AAA": 380445},
    "p415g": {"EEE": 448077, "EAE": 441295, "EEA": 443042, "EAA": 436832, "AAA": 258701},
}


@pytest.mark.parametrize("key", ROLLEN_TABELLE)
def test_rollen_tabelle(key):
    assert {k: D["rollen"][key][k]["knoten"] for k in ROLLEN_TABELLE[key]} == ROLLEN_TABELLE[key]
    werte = [E.fmt_int(ROLLEN_TABELLE[key][k]) if k in ROLLEN_TABELLE[key] else "–" for k in ("EEE", "EAE", "EEA", "EAA", "AAA")]
    if key == "p320g":
        werte[-1] = f"**{werte[-1]}**"
    _im_readme(" | ".join(werte) + " |")


@pytest.mark.parametrize("key", ["q8", "p320", "p320g"])
def test_rollen_live_wie_eingefroren(key):
    puzzle = A.aufgabe(key)
    kombis = [k for k in D["rollen"][key] if k != "optionen"]
    live = L.rollen_tabelle(puzzle.problem, L.enge_menge(key, puzzle), kombis)
    assert live == {k: D["rollen"][key][k] for k in kombis}
    if key.startswith("p"):
        assert puzzle.problem.n_options == D["rollen"][key]["optionen"] == (716 if key.endswith("g") else 1182)


def test_optionszahlen_und_faktoren_des_streichens():
    assert (D["rollen"]["p415"]["optionen"], D["rollen"]["p415g"]["optionen"]) == (1618, 1375)
    g, v = ROLLEN_TABELLE["p320g"], ROLLEN_TABELLE["p320"]
    assert round(g["EAA"] / g["AAA"], 2) == 9.97 and round(g["EEE"] / g["AAA"], 2) == 15.52
    assert round(v["EAA"] / v["AAA"], 2) == 1.25
    _im_readme("1,25-Fache", "9,97-Fache", "15,52-Fache", "9,97-fach", "12 542 auf 1 258", "27 202 auf 21 802",
               "12 542 gegen 1 258", "3×20, 1 182 Optionen", "3×20, 716 Optionen", "4×15, 1 618 Optionen", "4×15, 1 375 Optionen")


def test_nur_teile():
    t = D["nur_teile"]
    assert t["p320"] == {"knoten": 20_000_000, "loesungen": 0, "abbruch": True}
    assert t["p415"] == {"knoten": 20_000_000, "loesungen": 14, "abbruch": True}
    assert t["p320g"] == {"knoten": 11617, "loesungen": 2, "abbruch": False}
    puzzle = A.aufgabe("p320g")
    r = solve(puzzle.problem, branch_items=range(60, 72))
    assert (r.nodes, r.solutions) == (11617, 2)
    _im_readme("bis dahin 0 bzw. 14 Lösungen", "11 617 Knoten")


def test_lateinische_quadrate():
    w = D["latein"]
    assert w["10"]["ZZZ"] == {"median": 96.5, "max": 2724, "abbrueche": 0, "anzahl": 20}
    assert [w["10"][k]["median"] for k in ("ZAA", "AAA")] == [60, 60] and [w["10"][k]["max"] for k in ("ZAA", "AAA")] == [68, 64]
    assert (w["14"]["ZZZ"]["median"], w["14"]["ZZZ"]["abbrueche"]) == (242.5, 5)
    assert [(w["14"][k]["median"], w["14"][k]["max"], w["14"][k]["abbrueche"]) for k in ("ZAA", "AAA")] == [(117, 167, 0), (117, 147, 0)]
    _im_readme("EEE Median 96,5 (größter 2 724), EAA 60 (68), AAA 60 (64)", "EEE Median 242,5 mit **5 von 20 abgebrochen**",
               "EAA 117 (167), AAA 117 (147)", "Budget 2 000 000")


def test_lateinische_quadrate_n10_live():
    from itw_sudoku import latein_mit_loechern
    werte = []
    for seed in range(1, 21):
        r = latein_mit_loechern(10, 60, seed)
        werte.append(suche(r.problem, L.rollen_fuer(r.problem, range(r.n_zellen), "EAA"), first_only=True).nodes)
    assert (median(werte), max(werte)) == (60, 68)


# ------------------------------------------------------------------------------------------------ Reihenfolge, Zufall, Gleichstand

def test_reihenfolge_tabelle():
    r = D["reihenfolge"]
    assert [r[k]["knoten"] for k in ("v_fest kurz fest", "v_fest kurz kleinste", "v_fest lang kleinste", "v_frei kurz fest")] == \
        [39046, 21802, 21804, 71190]
    assert r["v_fest lang fest"] == {"knoten": 20_000_000, "loesungen": 0, "abbruch": True}
    assert solve(A.aufgabe("p320").problem, rule="first").nodes == 39046
    assert solve(A.aufgabe("p320z").problem).nodes == 21804
    assert solve(A.aufgabe("p320").problem).nodes == 21802
    _im_readme("| feste Folge | 39 046 | mehr als 20 000 000", "| kleinste Liste | 21 802 | 21 804 |", "71 190 Knoten, mit Wurzel gezählt 71 191")


def test_zufaelliges_item():
    z = D["zufall"]
    erwartet = {"q8": {"ohne": (2845, 2629, 3073), "mit": (1268.5, 1194, 1468)},
                "q10": {"ohne": (59264.5, 55437, 65217), "mit": (19200, 17417, 21443)}}
    for key, je in erwartet.items():
        for art, (med, lo, hi) in je.items():
            w = z[key][art]["knoten"]
            assert len(w) == 20 and (median(w), min(w), max(w)) == (med, lo, hi)
    for art in ("ohne", "mit"):
        assert z["p320"][art]["abbrueche"] == 5 == len(z["p320"][art]["knoten"])
    assert z["p320"]["budget"] == 1_000_000 and z["p320"]["kleinste"] == 21802
    _im_readme("Median 2 845 (2 629 bis 3 073)", "1 268,5 (1 194 bis 1 468)", "59 264,5 (55 437 bis 65 217)",
               "19 200 (17 417 bis 21 443)", "alle 5 Seeds, mit und ohne Prüfung, nach 1 000 000")


@pytest.mark.parametrize("art, pruefen", [("ohne", False), ("mit", True)])
def test_zufaelliges_item_live(art, pruefen):
    p = A.aufgabe("q8").problem
    assert [L.zufall_lauf(p, pruefen, s)["knoten"] for s in range(1, 21)] == D["zufall"]["q8"][art]["knoten"]


GLEICHSTAND_TABELLE = {"q8": (1198, 1198, 947, 1095, 10), "q10": (16447, 16447, 11717, 15107, 10),
                       "q12": (327812, 327812, 227330, 267993, 3), "p320": (21802, 23067, 21941, 23830, 10),
                       "p415": (380445, 431095, 383560, 427425, 3)}


@pytest.mark.parametrize("key", GLEICHSTAND_TABELLE)
def test_gleichstand_tabelle(key):
    g = D["gleichstand"][key]
    klein, gross, lo, hi, m = GLEICHSTAND_TABELLE[key]
    assert (g["klein"], g["gross"], min(g["zufall"]), max(g["zufall"]), len(g["zufall"])) == (klein, gross, lo, hi, m)
    _im_readme(f"| {E.fmt_int(klein)} | {E.fmt_int(gross)} | {E.fmt_int(lo)} bis {E.fmt_int(hi)} ({m}) |")


def test_zufaelliger_gleichstand_unter_der_nummernregel():
    g = D["gleichstand"]
    damen = [(w, g[k]["klein"]) for k in ("q8", "q10", "q12") for w in g[k]["zufall"]]
    assert len(damen) == 23 and all(w < klein for w, klein in damen)
    for key in ("p320", "p415"):
        assert all(w >= g[key]["klein"] for w in g[key]["zufall"])
    assert (round(g["sudoku"]["median"], 2), round(g["sudoku"]["min"], 2), round(g["sudoku"]["max"], 2)) == (1.0, 0.47, 3.23)
    _im_readme("jeder der 23 vorgerechneten zufälligen Gleichstände unter", "im Median 1,00, Spanne 0,47 bis 3,23")


def test_weitere_zufalls_seeds_liegen_beim_3x20_auch_darunter():
    """Über die vorgerechneten Seeds hinaus: bei den Zufalls-Seeds 11 bis 60 liegen zwölf unter der Nummernregel."""
    p = A.aufgabe("p320").problem
    klein = D["gleichstand"]["p320"]["klein"]
    werte = {s: L.gleichstand_lauf(p, "zufall", s) for s in range(11, 61)}
    unter = {s: w for s, w in werte.items() if w < klein}
    assert (len(werte), len(unter), min(werte, key=werte.get), min(werte.values())) == (50, 12, 40, 20791)
    _im_readme("von den Zufalls-Seeds 11 bis 60 zwölf darunter (kleinster Wert 20 791 beim Zufalls-Seed 40)")


@pytest.mark.parametrize("key", ["q8", "q10"])
def test_gleichstand_live_wie_eingefroren(key):
    p = A.aufgabe(key).problem
    g = D["gleichstand"][key]
    assert L.gleichstand_lauf(p, "klein") == g["klein"] and L.gleichstand_lauf(p, "gross") == g["gross"]
    assert [L.gleichstand_lauf(p, "zufall", s) for s in range(1, 11)] == g["zufall"]
    assert L.gleichstand_lauf(p, "gross", einer_gleichstand="klein") == g["gross_einer_klein"]


def test_fruehere_werte_mit_der_alten_einer_regel():
    g = D["gleichstand"]
    assert [g[k]["gross_einer_klein"] for k in ("q8", "q10", "q12", "p415")] == [1187, 16316, 326742, 431026]
    _im_readme("früher 1 187, 16 316, 326 742", "früher 431 026, jetzt 431 095", "Sudoku-Spanne jetzt bis 3,23")


# ------------------------------------------------------------------------------------------------ Kosten

KOSTEN = {
    "q8": {"fest": (2056, 30577, 0, None), "kleinste": (1198, 21121, 7104, 1.33), "ab0": (1198, 21121, 6527, 1.45),
           "ab1": (1372, 22879, 3984, 1.93)},
    "q10": {"fest": (35538, 540439, 0, None), "kleinste": (16447, 308947, 115630, 2.00), "ab0": (16447, 308947, 104789, 2.21),
            "ab1": (19602, 341013, 65403, 3.05)},
    "p320": {"fest": (39046, 13906771, 0, None), "kleinste": (21802, 7682880, 687306, 9.06),
             "ab0": (21802, 7682880, 391956, 15.88), "ab1": (22791, 7825474, 353502, 17.20)},
}


@pytest.mark.parametrize("key", KOSTEN)
def test_kosten_tabelle(key):
    w = D["kosten"][key]
    for variante, (knoten, updates, gelesen, c) in KOSTEN[key].items():
        assert (w[variante]["knoten"], w[variante]["updates"], w[variante]["gelesen"]) == (knoten, updates, gelesen)
        if c is not None:
            assert round(L.c_stern(w, variante), 2) == c
            assert E.fmt_dec(c) in README
    for variante, (knoten, updates, gelesen, _) in KOSTEN[key].items():
        for zahl in (knoten, updates, gelesen):
            if zahl:
                assert E.fmt_int(zahl) in README, (key, variante, zahl)


@pytest.mark.parametrize("key", ["q8", "q10"])
def test_kosten_live_wie_eingefroren(key):
    assert L.kosten_eintrag(A.aufgabe(key).problem) == D["kosten"][key]


def test_kosten_sudoku():
    s = D["kosten"]["sudoku"]
    assert s["fest"]["abbrueche"] == 20 and s["kleinste"]["abbrueche"] == 0
    assert round(s["kleinste"]["gelesen"] / s["kleinste"]["updates"], 2) == 7.33
    assert round(s["ab1_gegen_kleinste"]["knoten"], 3) == 1.047 and round(s["ab1_gegen_kleinste"]["gelesen"], 2) == 0.24
    assert L.c_stern(s, "kleinste") is None
    _im_readme("7,33 Längen", "1,047-Fache", "0,24-Fache")


# ------------------------------------------------------------------------------------------------ zwei Aufgaben

FOKUS_ZEILEN = {
    ("dom210", "m6"): ((84335, 944), (84335, 944), (476380, 5349), 1263),
    ("q8", "dom26"): ((15618, 15618), (5246, 15618), (6104, 26772), 1242),
    ("dom45", "q6"): ((10809, 10809), (10809, 1546), (14846, 1776), 469),
}


@pytest.mark.parametrize("paar", FOKUS_ZEILEN)
def test_fokus_tabelle_live(paar):
    e = L.fokus(*paar)
    assert e == D["fokus"]["paare"][" ".join(paar)]
    kleinste, block, fest, getrennt = FOKUS_ZEILEN[paar]
    assert tuple(e["laeufe"][f"kleinste {z}"]["knoten"] for z in "AB") == kleinste
    assert tuple(e["laeufe"][f"blockweise {z}"]["knoten"] for z in "AB") == block
    assert tuple(e["laeufe"][f"fest {z}"]["knoten"] for z in "AB") == fest
    assert e["a"]["knoten"] + e["b"]["knoten"] == getrennt
    _im_readme(*(E.fmt_int(n) for n in (*kleinste, *block, *fest, getrennt)))


def test_domino_reihe_mit_dem_verstuemmelten_brett():
    knoten, loesungen = [], []
    for k in ("dom22", "dom24", "dom26", "dom28", "dom210"):
        e = D["fokus"]["paare"][f"{k} m6"]
        loesungen.append(e["a"]["loesungen"])
        knoten.append(e["laeufe"]["kleinste A"]["knoten"])
        assert e["laeufe"]["kleinste B"]["knoten"] == 944 == e["b"]["knoten"]
    assert loesungen == [2, 5, 13, 34, 89] and knoten == [1892, 4735, 12316, 32216, 84335]
    assert round(84335 / 944, 2) == 89.34
    _im_readme("(2, 5, 13, 34, 89 Lösungen) ergibt 1 892, 4 735, 12 316, 32 216 und 84 335", "89,34-Fachen")


def test_sechsunddreissig_summen_auf_einer_blockreihenfolge():
    f = D["fokus"]
    paare = list(f["paare"].values()) + list(f["weitere"].values())
    assert len(paare) == 16 and len(f["sudoku_paare"]) == 20
    assert all(E.fokus_lage(e) == "eine" for e in paare)
    assert all(p["knoten"] in (p["ab"], p["ba"]) for p in f["sudoku_paare"])
    assert not [k for k in list(f["paare"]) + list(f["weitere"]) if "ring" in k or "dreieck" in k]
    _im_readme("In allen 36 ausgesuchten Summen (16 aus Dominos, Damen und verstümmelten Brettern, dazu 20 Paare")


def test_weitere_summen_live():
    for a, b in (("m4", "m4"), ("q8", "q6"), ("dom44", "m6")):
        assert L.fokus(a, b) == D["fokus"]["weitere"][f"{a} {b}"]


def test_springen():
    s = D["springen"]
    summe = {k: sum(f[k] for f in s) for k in ("summen", "eine", "unter", "zwischen", "ueber")}
    assert summe == {"summen": 5500, "eine": 3935, "unter": 735, "zwischen": 651, "ueber": 179}
    assert round(max(f["max_zur_schlechteren"] for f in s), 2) == 1.43
    assert [f["ueber"] for f in s if f["familie"][1] == 2] == [0, 0]
    _im_readme("5 500 Summen", "3 935-mal genau eine Blockreihenfolge, 735-mal **weniger**", "651-mal dazwischen, 179-mal **mehr**",
               "das 1,43-Fache der schlechteren", "Optionsgröße 2 nie mehr als beide")


def test_springen_erste_familie_live():
    live = L.spring_familie(L.SPRING_FAMILIEN[0])
    live["familie"] = list(L.SPRING_FAMILIEN[0])
    assert live == D["springen"][0]


def test_readme_verweist_auf_die_messdatei_und_das_werkzeug():
    _im_readme("itw_messungen.json", "tools/itw_make_messungen.py", "--check")
