"""Verdikte an von Hand gesetzten Werten: jeder Zweig und jede Zahl im Text."""

import itw_evaluation as E

S = E.STUFEN


def _leiter(a, b, c, d, abbruch=()):
    return {s: {"knoten": n, "abbruch": s in abbruch, "gelesen": 0, "loesungen": 1} for s, n in zip(S, (a, b, c, d))}


def test_zahlformate():
    assert E.fmt_int(1234567) == "1 234 567"
    assert E.fmt_dec(1.005 + 1e-9) == "1,01"
    assert E.fmt_med(68.5) == "68,5" and E.fmt_med(60.0) == "60" and E.fmt_med(7128.5) == "7 128,5"
    assert E.fmt_knoten({"knoten": 20000000, "abbruch": True}) == "mehr als 20 000 000"


def test_verdict_hand():
    lsg = {s: frozenset([frozenset([1, 5])]) for s in S}
    kind, text = E.verdict_hand(dict(zip(S, (6, 5, 4, 3))), lsg)
    assert kind == "success" and "6, 5, 4, 3 Knoten" in text and "dieselbe eine Lösung" in text
    kind, text = E.verdict_hand({s: 3 for s in S}, lsg)
    assert kind == "info" and "Mit dieser Nummerierung haben die vier Stufen hier dieselbe Knotenzahl" in text
    anders = dict(lsg, kleinste=frozenset())
    assert E.verdict_hand(dict(zip(S, (6, 5, 4, 3))), anders)[0] == "error"
    leer = {s: frozenset() for s in S}
    assert "keine Lösung in jeder Stufe" in E.verdict_hand(dict(zip(S, (6, 5, 4, 3))), leer)[1]


def test_verdict_leiter_zweige():
    kind, text = E.verdict_leiter("X", _leiter(1000, 900, 800, 100))
    assert kind == "success" and "Knotenzahl durch 1,25" in text and "obendrauf durch 8,00" in text
    assert "die Wahl der kürzesten Liste, mehr" in text
    assert "feste Folge 1 000 Knoten" in text
    kind, text = E.verdict_leiter("X", _leiter(1000, 500, 100, 90))
    assert "die Prüfungen mehr als die letzte Stufe" in text and "durch 10,00" in text and "durch 1,11" in text
    kind, text = E.verdict_leiter("X", _leiter(400, 300, 200, 100))
    assert kind == "info" and "gleich viel" in text
    kind, text = E.verdict_leiter("X", _leiter(7, 7, 7, 7))
    assert kind == "info" and "Mit dieser Nummerierung unterscheiden sich die Stufen" in text and "Prüfungen" not in text
    kind, text = E.verdict_leiter("X", _leiter(50, 60, 70, 80))
    assert kind == "warning" and "mehr" in text
    kind, text = E.verdict_leiter("X", _leiter(100000, 900, 500, 100, abbruch=("fest",)))
    assert "mehr als 100 000" in text and "mindestens durch 200,00" in text
    assert E.verdict_leiter("X", _leiter(10, 10, 10, 100, abbruch=("kleinste",)))[0] == "warning"
    assert E.verdict_leiter("X", _leiter(0, 0, 0, 0))[0] == "info"


def test_verdict_enden():
    kind, text = E.verdict_enden("6×10", {"fest": {"knoten": 20, "abbruch": False}, "kleinste": {"knoten": 8, "abbruch": False}})
    assert kind == "success" and "die feste Folge braucht das 2,50-Fache" in text and "Zwischenstufen sind hier nicht gemessen" in text


def _mediane(fe, kl, abbr=20, abbr_fe=0):
    d = {s: {"median": 100.0, "abbrueche": 0, "gelesen": 1, "ohne_verzweigung": 0} for s in S}
    d["fest"] = {"median": 97744.5, "abbrueche": abbr, "gelesen": 0, "ohne_verzweigung": 0}
    d["fest+leer+einer"] = {"median": fe, "abbrueche": abbr_fe, "gelesen": 1, "ohne_verzweigung": 12}
    d["kleinste"] = {"median": kl, "abbrueche": 0, "gelesen": 1, "ohne_verzweigung": 12}
    return d


def test_verdict_sudoku_leiter():
    gegen = _mediane(81, 77.5)
    kind, text = E.verdict_sudoku_leiter(_mediane(74.5, 68.5), 40, gegen)
    assert kind == "success" and "74,5 Knoten, volle Regel 68,5" in text and "20 von 40" in text and "97 744,5" in text
    assert "Zellen zuerst nummeriert (Median)" in text and "mit den Ziffern-Items zuerst: 81 und 77,5" in text
    assert "Mit dieser Nummerierung leisten die Prüfungen fast alles" in text
    assert "obendrauf noch deutlich mehr" in E.verdict_sudoku_leiter(_mediane(500, 100), 40, gegen)[1]
    assert E.verdict_sudoku_leiter(_mediane(74.5, 68.5, abbr_fe=1), 40, gegen)[0] == "warning"


def _eintraege(paare):
    return [{"zellen": z, "rollen": {"EAA": {"knoten": a}, "AAA": {"knoten": b}}} for z, a, b in paare]


def test_sudoku_rollen_vergleich_und_verdikt():
    v = E.sudoku_rollen_vergleich(_eintraege([(50, 50, 50), (50, 100, 50), (50, 300, 100)]), "EAA")
    assert v["median"] == 100 and v["gleich"] == 1 and v["verhaeltnis_median"] == 2.0 and v["verhaeltnis_max"] == 3.0
    assert v["verhaeltnis_min"] == 1.0 and v["ohne_verzweigung"] == 1 and v["anzahl"] == 3
    assert (v["mehr"], v["weniger"], v["median_alle"]) == (2, 0, 50)
    # andere Nummerierung: eins gleich, eins weniger, eins mehr (von Hand)
    g = E.sudoku_rollen_vergleich(_eintraege([(1, 7, 7), (1, 6, 8), (1, 11, 10)]), "EAA")
    assert (g["gleich"], g["weniger"], g["mehr"], g["median"], g["median_alle"]) == (1, 1, 1, 7, 8)
    kind, text = E.verdict_sudoku_menge(v, "EAA", g)
    assert kind == "warning" and "2,00-Fache" in text and "3,0" in text and "1 von 3" in text
    assert "keinem Rätsel sind es mit dieser Nummerierung weniger" in text
    assert "Mit den Zellen zuerst nummeriert je Rätsel im Median" in text and "Mit den Ziffern-Items zuerst" in text
    assert "verzweigen: Zellen, leere Liste suchen: alle, Einer nehmen: alle" in text
    w = E.sudoku_rollen_vergleich(_eintraege([(1, 5, 5), (1, 9, 9), (1, 4, 4)]), "EAA")
    kind, text = E.verdict_sudoku_menge(w, "EAA", g)
    assert kind == "success" and "kostet nichts" not in text
    assert "Mit den Zellen zuerst nummeriert sind es in **3 von 3** Rätseln genau so viele Knoten" in text
    assert "Mit den Ziffern-Items zuerst und den Zellen zuletzt sind es nur in 1 von 3 Rätseln gleich viele" in text
    assert "1-mal weniger, 1-mal mehr; Mediane 7 gegen 8" in text and "Fache" not in text   # Verhältnis im Median 1
    assert "je Rätsel im Median das 2,00-Fache)" in E.verdict_sudoku_menge(w, "EAA", v)[1]
    assert "nur in" not in E.verdict_sudoku_menge(w, "EAA", w)[1]                 # andere Nummerierung ebenso gleich
    kind, text = E.verdict_sudoku_menge(w, "AAA", g)
    assert kind == "info" and "Mit den Zellen zuerst nummeriert Median 5 Knoten, mit den Ziffern-Items zuerst 7" in text
    meist = E.sudoku_rollen_vergleich(_eintraege([(1, 5, 5), (1, 9, 9), (1, 12, 8)]), "EAA")
    kind, text = E.verdict_sudoku_menge(meist, "EAA", g)
    assert kind == "info" and "Mit den Zellen zuerst nummeriert sind es im Median je Rätsel gleich viele" in text
    assert "größtes Verhältnis 1,50" in text and "2 von 3" in text and "Mit den Ziffern-Items zuerst" in text
    gemischt = E.sudoku_rollen_vergleich(_eintraege([(1, 2, 5), (1, 3, 9)]), "EAA")
    text = E.verdict_sudoku_menge(gemischt, "EAA", g)[1]
    assert "(weniger)" in text and "keinem Rätsel" not in text


def test_verdict_menge():
    kind, text = E.verdict_menge("X", "Felder", "EAA", 12542, 19527, 1258, True)
    assert kind == "warning" and "12 542 Knoten" in text and "9,97-Fache" in text and "19 527" in text
    kind, text = E.verdict_menge("X", "Reihen", "EAA", 10, 20, 10, True)
    assert kind == "success" and "Mit dieser Nummerierung (Reihen zuerst) hat die Einschränkung hier dieselbe" in text
    assert E.verdict_menge("X", "Reihen", "AAA", 10, 20, 10, True)[0] == "info"
    kind, text = E.verdict_menge("X", "Reihen", "EAA", 5, 20, 10, True)
    assert kind == "info" and "mit allen Items das 2,00-Fache davon" in text and "weniger" in text
    assert E.verdict_menge("X", "Reihen", "EAA", 10, 20, 10, False)[0] == "error"
    kind, text = E.verdict_menge("X", "Reihen", "EAA", 1200, 1360, 1198, True)            # unter 1 % mehr
    assert kind == "info" and "Mit dieser Nummerierung (Reihen zuerst) nur 2 Knoten mehr als mit allen Items" in text
    assert "Fache" not in text
    assert E.verdict_menge("X", "Reihen", "EAA", 101, 200, 100, True)[0] == "warning"      # genau 1 % mehr


def _k(n, abbruch=False):
    return {"knoten": n, "abbruch": abbruch}


def test_verdict_reihenfolge():
    kind, text = E.verdict_reihenfolge(_k(39046), _k(20000000, True), _k(21802), _k(21804))
    assert kind == "success" and "39 046" in text and "mehr als 20 000 000" in text and "21 802 bzw. 21 804" in text
    assert E.verdict_reihenfolge(_k(5), _k(5), _k(4), _k(4))[0] == "info"


def test_verdict_gleichstand():
    kind, text = E.verdict_gleichstand("8 Damen", 100, 90, 80, 7, [70, 80, 90])
    assert kind == "warning" and "Alle 3 vorgerechneten" in text and "Zufalls-Seed 7 80" in text
    kind, text = E.verdict_gleichstand("X", 100, 110, 105, 1, [100, 120])
    assert "Keiner der 2" in text and "mit anderen Zufalls-Seeds kann das vorkommen" in text and kind == "info"
    kind, text = E.verdict_gleichstand("X", 100, 90, 95, 1, [90, 120, 80])
    assert "2 von 3" in text and "1 nicht darunter" in text
    assert "haben alle Gleichstandsregeln dieselbe Knotenzahl" in E.verdict_gleichstand("X", 6, 6, 6, 1, [6, 6])[1]


def _kw(**abweichend):
    w = {v: {"knoten": 100, "updates": 500, "gelesen": 200} for v in ("fest", "kleinste", "ab0", "ab1")}
    w["fest"] = {"knoten": 200, "updates": 1000, "gelesen": 0, "abbruch": False}
    for k, v in abweichend.items():
        w[k] = dict(w[k], **v)
    return w


def test_verdict_kosten():
    kind, text = E.verdict_kosten("8 Damen", _kw(), "kleinste", "kleinste, ganze Liste", 2.5)
    assert kind == "success" and "mehr als 2,50 Aushängungen" in text and "500 Aushängungen" in text
    kind, text = E.verdict_kosten("X", _kw(ab1={"knoten": 120}), "ab1", "ab1", 3.0)
    assert "braucht dafür mehr Knoten als die ganze Liste (100)" in text
    assert "mehr Knoten" not in E.verdict_kosten("X", _kw(), "ab1", "ab1", 3.0)[1]
    assert "umsonst: derselbe Baum" in E.verdict_kosten("X", _kw(), "ab0", "ab0", 3.0)[1]
    assert "ändert der Abbruch bei 0" in E.verdict_kosten("X", _kw(ab0={"knoten": 101}), "ab0", "ab0", 3.0)[1]
    kind, text = E.verdict_kosten("S", _kw(fest={"abbrueche": 20}, kleinste={"gelesen": 1500}), "kleinste", "k", None)
    assert kind == "info" and "20-mal nicht ans Ende" in text and "3,00 Längen" in text
    kind, text = E.verdict_kosten("X", _kw(), "kleinste", "k", None)
    assert kind == "info" and "spart die Variante keine Aushängungen" in text


def _fokus(ka, kb, ba, bb, fa=999, fb=999, na=10, sa=2, nb=4, abbruch=False):
    laeufe = {"kleinste A": _k(ka, abbruch), "kleinste B": _k(kb), "blockweise A": _k(ba), "blockweise B": _k(bb),
              "fest A": _k(fa), "fest B": _k(fb)}
    return {"a": {"knoten": na, "loesungen": sa}, "b": {"knoten": nb, "loesungen": 0}, "laeufe": laeufe,
            "formel": {"A": ba, "B": bb}}


def test_verdict_fokus_zweige():
    e = _fokus(84335, 944, 84335, 944, na=319, sa=89, nb=944)
    kind, text = E.verdict_fokus("X", e, "kleinste", "A")
    assert kind == "warning" and "entscheidet die Nummerierung" in text and "A zuerst 84 335, B zuerst 944" in text
    assert "die größere Zahl ist das 89,34-Fache der kleineren" in text and "zusammen 1 263" in text and "A zuerst nummeriert:** 84 335 Knoten" in text
    kind, text = E.verdict_fokus("X", _fokus(30, 30, 20, 40), "kleinste", "A")
    assert kind == "info" and "zwischen den beiden Blockreihenfolgen (20 und 40)" in text
    kind, text = E.verdict_fokus("X", _fokus(50, 50, 20, 40), "kleinste", "A")
    assert kind == "warning" and "Springen zwischen den Teilen schadet" in text
    kind, text = E.verdict_fokus("X", _fokus(10, 10, 20, 40), "kleinste", "A")
    assert kind == "info" and "Springen zwischen den Teilen nützt" in text
    kind, text = E.verdict_fokus("X", _fokus(40, 40, 20, 40), "kleinste", "A")
    assert kind == "warning" and "nicht wie die bessere (20 gegen 40)" in text
    kind, text = E.verdict_fokus("X", _fokus(20, 20, 20, 40), "kleinste", "A")
    assert kind == "success" and "die bessere Blockreihenfolge (20 gegen 40)" in text
    kind, text = E.verdict_fokus("X", _fokus(20, 20, 20, 20), "blockweise", "B")
    assert kind == "info" and "erst Teil B:** 20 Knoten" in text and "an der Reihenfolge der Blöcke liegt hier nichts" in text
    assert E.verdict_fokus("X", _fokus(1, 1, 1, 1, abbruch=True), "kleinste", "A")[0] == "warning"
    kaputt = _fokus(20, 20, 20, 40)
    kaputt["formel"]["A"] = 21
    assert E.verdict_fokus("X", kaputt, "kleinste", "A")[0] == "error"


def test_fokus_lage():
    assert [E.fokus_lage(_fokus(k, k, 20, 40)) for k in (20, 40, 10, 30, 50)] == ["eine", "eine", "unter", "zwischen", "ueber"]


def test_faktoren_und_vergleichssatz():
    leitern = {k: {"fest": {"knoten": 200}, "kleinste": {"knoten": 100}} for k in E.VERGLEICHSMENGE}
    leitern["p610"] = {"fest": {"knoten": 732}, "kleinste": {"knoten": 100}}
    f = E.faktoren_fest_kleinste(leitern)
    satz = E.vergleichssatz(f)
    assert "9 Aufgaben" in satz and "die feste Folge das **2,00- bis 7,32-Fache** der Knoten der kleinsten Liste" in satz
