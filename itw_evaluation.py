"""Verdikte als reine Funktionen (Art, Text) aus gerechneten Werten, dazu die Zahlformate. Die App ruft `getattr(st, Art)(Text)`.

Jede Zahl im Verdikt kommt aus den Argumenten; eine Wahl ohne Wirkung meldet keine Wirkung. Zähleinheit: Knoten = gesetzte
Optionen ohne die Wurzel."""

from __future__ import annotations

from statistics import median

STUFEN = ("fest", "fest+leer", "fest+leer+einer", "kleinste")


def fmt_int(n: int) -> str:
    """Ganzzahl mit Leerzeichen als Tausendertrenner."""
    return f"{n:,}".replace(",", " ")


def fmt_dec(x: float, places: int = 2) -> str:
    return f"{x:.{places}f}".replace(".", ",")


def fmt_med(x: float) -> str:
    """Ein Median ganzer Zahlen: ganzzahlig oder mit einer Nachkommastelle."""
    return fmt_int(int(x)) if float(x).is_integer() else f"{int(x):,}".replace(",", " ") + "," + f"{x:.1f}".split(".")[1]


def fmt_knoten(eintrag: dict) -> str:
    """Knotenzahl eines Laufs; ein am Budget abgebrochener Lauf ist nur eine Untergrenze."""
    return ("mehr als " if eintrag.get("abbruch") else "") + fmt_int(eintrag["knoten"])


def _faktor(a: float, b: float) -> str:
    return f"das {fmt_dec(a / b)}-Fache"


# ------------------------------------------------------------------------------------------------ Experiment 1: von Hand

def verdict_hand(knoten: dict, loesungen: dict) -> tuple[str, str]:
    """`knoten`: Stufe -> Knoten; `loesungen`: Stufe -> Menge der Lösungen (frozensets von Optionsnummern)."""
    mengen = [loesungen[s] for s in STUFEN]
    if any(m != mengen[0] for m in mengen):
        return "error", "Die Stufen finden verschiedene Lösungen."
    zahlen = ", ".join(fmt_int(knoten[s]) for s in STUFEN)
    anzahl = len(mengen[0])
    wort = {0: "keine Lösung in jeder Stufe", 1: "in jeder Stufe dieselbe eine Lösung"}.get(
        anzahl, f"in jeder Stufe dieselben {fmt_int(anzahl)} Lösungen")
    text = (f"**Handmatrix: {zahlen} Knoten** (feste Folge, dann Leer-Prüfung, dann Einer-Züge, dann kleinste Liste), "
            f"{wort}.")
    if len({knoten[s] for s in STUFEN}) == 1:
        return "info", text + " Mit dieser Nummerierung haben die vier Stufen hier dieselbe Knotenzahl."
    return "success", text


# ------------------------------------------------------------------------------------------------ Experiment 2: Leiter

def stufen_faktoren(leiter: dict) -> dict:
    """Die Zerlegung des Faktors fest/kleinste in „Prüfungen mit fester Folge“ und „kürzeste Liste obendrauf“."""
    k = {s: leiter[s]["knoten"] for s in STUFEN}
    return {"gesamt": k["fest"] / k["kleinste"], "pruefungen": k["fest"] / k["fest+leer+einer"],
            "letzte": k["fest+leer+einer"] / k["kleinste"]}


def verdict_leiter(name: str, leiter: dict) -> tuple[str, str]:
    """`leiter`: Stufe -> {"knoten", "abbruch"}. Ein abgebrochenes Ende macht seinen Faktor zur Untergrenze."""
    if any(leiter[s]["knoten"] == 0 for s in STUFEN):
        return "info", f"**{name}:** Hier setzt mindestens eine Stufe keine einzige Option; es gibt nichts zu vergleichen."
    fk = leiter["fest"]
    unten = "mindestens " if fk.get("abbruch") else ""
    f = stufen_faktoren(leiter)
    if len({leiter[s]["knoten"] for s in STUFEN}) == 1:
        return "info", (f"**{name}:** alle vier Stufen {fmt_int(fk['knoten'])} Knoten. "
                        "Mit dieser Nummerierung unterscheiden sich die Stufen in der Knotenzahl nicht.")
    text = (f"**{name}:** feste Folge {fmt_knoten(fk)} Knoten, mit Leer- und Einer-Prüfung (Folge bleibt fest) "
            f"{fmt_knoten(leiter['fest+leer+einer'])}, kleinste Liste {fmt_knoten(leiter['kleinste'])}. ")
    if leiter["fest+leer+einer"].get("abbruch") or leiter["kleinste"].get("abbruch"):
        return "warning", text + "Mindestens eine Stufe bricht am Knotenbudget ab; die Faktoren sind nicht bestimmt."
    text += (f"Die Prüfungen teilen die Knotenzahl {unten}durch {fmt_dec(f['pruefungen'])}, die Wahl der kürzesten Liste "
             f"obendrauf durch {fmt_dec(f['letzte'])}. ")
    if f["gesamt"] < 1:
        return "warning", text + "Insgesamt braucht die kleinste Liste hier **mehr** Knoten als die feste Folge."
    if f["pruefungen"] > f["letzte"]:
        return "success", text + "**Hier bringen die Prüfungen mehr als die letzte Stufe.**"
    if f["pruefungen"] < f["letzte"]:
        return "success", text + "**Hier bringt die letzte Stufe, die Wahl der kürzesten Liste, mehr als die Prüfungen.**"
    return "info", text + "Beide Schritte bringen hier gleich viel."


def verdict_enden(name: str, leiter: dict) -> tuple[str, str]:
    """Nur die beiden Enden gemessen (6×10)."""
    fk, kk = leiter["fest"], leiter["kleinste"]
    return "success", (f"**{name}:** feste Folge {fmt_knoten(fk)} Knoten, kleinste Liste {fmt_knoten(kk)}: die feste "
                       f"Folge braucht {_faktor(fk['knoten'], kk['knoten'])}. Die Zwischenstufen sind hier nicht gemessen.")


def sudoku_mediane(eintraege: list[dict]) -> dict:
    """Je Stufe: Median der Knoten (ein Abbruch zählt mit dem Budget) und Zahl der Abbrüche, dazu ohne Verzweigung."""
    out = {}
    for s in STUFEN:
        werte = [e["leiter"][s] for e in eintraege]
        out[s] = {"median": median(v["knoten"] for v in werte), "abbrueche": sum(v["abbruch"] for v in werte),
                  "gelesen": median(v["gelesen"] for v in werte),
                  "ohne_verzweigung": sum((not v["abbruch"]) and v["knoten"] == e["zellen"] for e, v in zip(eintraege, werte))}
    return out


def verdict_sudoku_leiter(mediane: dict, anzahl: int, gegen: dict) -> tuple[str, str]:
    """`mediane`: gezeigte Nummerierung (Zellen zuerst); `gegen`: dieselben Rätsel mit den Ziffern-Items zuerst. Das Urteil
    gilt nur für die gezeigte Nummerierung."""
    fe, kl = mediane["fest+leer+einer"], mediane["kleinste"]
    fest = mediane["fest"]
    if fe["abbrueche"] or kl["abbrueche"]:
        return "warning", "Auch mit den Prüfungen brechen Rätsel am Knotenbudget ab."
    text = (f"**Sudoku, {anzahl} eigene minimale Rätsel, Zellen zuerst nummeriert (Median):** Leer- und Einer-Prüfung mit "
            f"fester Folge {fmt_med(fe['median'])} Knoten, volle Regel {fmt_med(kl['median'])} (dieselben Rätsel mit den "
            f"Ziffern-Items zuerst: {fmt_med(gegen['fest+leer+einer']['median'])} und {fmt_med(gegen['kleinste']['median'])}). "
            f"Ohne jede Prüfung bricht die feste Folge mit den Zellen zuerst in {fest['abbrueche']} von {anzahl} Rätseln am "
            f"Budget ab (Median dann Untergrenze: {fmt_med(fest['median'])}). ")
    if fe["median"] <= 2 * kl["median"]:
        return "success", text + ("**Mit dieser Nummerierung leisten die Prüfungen fast alles, die kürzeste Liste obendrauf "
                                  "wenig.**")
    return "success", text + "Mit dieser Nummerierung bringt die kürzeste Liste obendrauf noch deutlich mehr."


VERGLEICHSMENGE = ("q8", "q9", "q10", "q11", "q12", "p320", "p415", "p512", "p610")


def faktoren_fest_kleinste(leiter_vorgerechnet: dict) -> dict:
    """Knoten feste Folge geteilt durch kleinste Liste, je Aufgabe der Vergleichsmenge (Damen 8 bis 12 und die vier
    Pentomino-Rechtecke, vollständige Suche)."""
    return {k: leiter_vorgerechnet[k]["fest"]["knoten"] / leiter_vorgerechnet[k]["kleinste"]["knoten"] for k in VERGLEICHSMENGE}


def vergleichssatz(faktoren: dict) -> str:
    return (f"Auf **{len(faktoren)} Aufgaben** (Damen n = 8 bis 12 und die Pentomino-Rechtecke 3×20, 4×15, 5×12 und 6×10, "
            f"jeweils alle Lösungen, Knoten ohne Wurzel, Pentomino-Felder mit der kurzen Seite zuerst) braucht die feste "
            f"Folge das **{fmt_dec(min(faktoren.values()))}- bis {fmt_dec(max(faktoren.values()))}-Fache** der Knoten der "
            "kleinsten Liste.")


# --------------------------------------------------------------------------------------------- Experiment 3: Menge

KOMBI_ROLLEN = ("verzweigen", "leere Liste suchen", "Einer nehmen")


def kombi_text(kombi: str, eng_name: str) -> str:
    """„EAA“ -> „verzweigen: Zellen, leere Liste suchen: alle, Einer nehmen: alle“."""
    return ", ".join(f"{rolle}: {eng_name if z == 'E' else 'alle'}" for rolle, z in zip(KOMBI_ROLLEN, kombi))


def sudoku_rollen_vergleich(eintraege: list[dict], kombi: str) -> dict:
    """Über die Rätsel: Median der Belegung, in wie vielen gleich viele Knoten wie mit allen Items (AAA), Median und
    Spanne von Belegung / AAA, ohne Verzweigung."""
    werte = [e["rollen"][kombi]["knoten"] for e in eintraege]
    alle = [e["rollen"]["AAA"]["knoten"] for e in eintraege]
    verh = [w / a for w, a in zip(werte, alle)]
    return {"median": median(werte), "gleich": sum(w == a for w, a in zip(werte, alle)), "anzahl": len(werte),
            "mehr": sum(w > a for w, a in zip(werte, alle)), "weniger": sum(w < a for w, a in zip(werte, alle)),
            "median_alle": median(alle),
            "verhaeltnis_median": median(verh), "verhaeltnis_max": max(verh), "verhaeltnis_min": min(verh),
            "ohne_verzweigung": sum(w == e["zellen"] for w, e in zip(werte, eintraege)),
            "groesste": max(werte)}


def _sudoku_gegen_satz(vergleich: dict, gegen: dict) -> str:
    """Dieselbe Belegung gegen AAA mit der anderen Nummerierung (Ziffern-Items zuerst, Zellen zuletzt)."""
    nur = "nur " if gegen["gleich"] < vergleich["gleich"] else ""
    text = (f" Mit den Ziffern-Items zuerst und den Zellen zuletzt sind es {nur}in {gegen['gleich']} von {gegen['anzahl']} "
            f"Rätseln gleich viele Knoten wie mit allen Items (diese Belegung dort {gegen['weniger']}-mal weniger, "
            f"{gegen['mehr']}-mal mehr; Mediane {fmt_med(gegen['median'])} gegen {fmt_med(gegen['median_alle'])}")
    if gegen["verhaeltnis_median"] != 1:
        text += f", je Rätsel im Median {_faktor(gegen['verhaeltnis_median'], 1)}"
    return text + ")."


def verdict_sudoku_menge(vergleich: dict, kombi: str, gegen: dict) -> tuple[str, str]:
    """`vergleich`: gezeigte Nummerierung (Zellen zuerst); `gegen`: dieselbe Belegung mit den Ziffern-Items zuerst. Jede
    Aussage nennt ihre Nummerierung."""
    gleich, anzahl = vergleich["gleich"], vergleich["anzahl"]
    kopf = f"**Sudoku, {anzahl} Rätsel, {kombi_text(kombi, 'Zellen')}:** "
    median_satz = f"Mit den Zellen zuerst nummeriert Median {fmt_med(vergleich['median'])} Knoten"
    if kombi == "AAA":
        return "info", kopf + median_satz + (f", mit den Ziffern-Items zuerst {fmt_med(gegen['median'])}. Das ist die Belegung "
                                             "mit allen Items, an der die übrigen je Nummerierung gemessen werden.")
    kopf += f"Median {fmt_med(vergleich['median'])} Knoten. "
    if gleich == anzahl:
        return "success", kopf + (f"Mit den Zellen zuerst nummeriert sind es in **{gleich} von {anzahl}** Rätseln genau so "
                                  "viele Knoten wie mit allen Items in allen Rollen.") + _sudoku_gegen_satz(vergleich, gegen)
    if vergleich["verhaeltnis_median"] == 1:
        return "info", kopf + (f"Mit den Zellen zuerst nummeriert sind es im Median je Rätsel gleich viele Knoten wie mit allen "
                               f"Items in allen Rollen, größtes Verhältnis {fmt_dec(vergleich['verhaeltnis_max'])}; gleich "
                               f"viele in {gleich} von {anzahl} Rätseln.") + _sudoku_gegen_satz(vergleich, gegen)
    richtung = "mehr" if vergleich["verhaeltnis_median"] > 1 else "weniger"
    weniger = " In keinem Rätsel sind es mit dieser Nummerierung weniger." if vergleich["verhaeltnis_min"] >= 1 else ""
    return "warning", kopf + (f"Mit den Zellen zuerst nummeriert je Rätsel im Median "
                              f"**{_faktor(vergleich['verhaeltnis_median'], 1)}** der Knoten mit allen Items "
                              f"in allen Rollen ({richtung}), größtes Verhältnis {fmt_dec(vergleich['verhaeltnis_max'], 1)}; "
                              f"gleich viele in {gleich} von {anzahl}.{weniger}") + _sudoku_gegen_satz(vergleich, gegen)


def verdict_menge(name: str, eng_name: str, kombi: str, gewaehlt: int, eng_ueberall: int, alle_ueberall: int,
                  loesungen_gleich: bool) -> tuple[str, str]:
    """Eine Familie ohne Rätselreihe: die gewählte Belegung gegen „eng in allen Rollen“ und „alle in allen Rollen“."""
    if not loesungen_gleich:
        return "error", "Die Belegungen finden verschiedene Lösungszahlen: die Voraussetzung ist verletzt."
    text = (f"**{name}, {kombi_text(kombi, eng_name)}:** {fmt_int(gewaehlt)} Knoten (alle Items in allen Rollen: "
            f"{fmt_int(alle_ueberall)}; nur {eng_name} in allen Rollen: {fmt_int(eng_ueberall)}). ")
    if gewaehlt == alle_ueberall:
        if kombi == "AAA":
            return "info", text + "Das ist die Belegung mit allen Items."
        return "success", text + (f"**Mit dieser Nummerierung ({eng_name} zuerst) hat die Einschränkung hier dieselbe "
                                  "Knotenzahl wie alle Items.**")
    if gewaehlt > alle_ueberall and gewaehlt < 1.01 * alle_ueberall:
        return "info", text + (f"Mit dieser Nummerierung ({eng_name} zuerst) nur {fmt_int(gewaehlt - alle_ueberall)} Knoten "
                               "mehr als mit allen Items.")
    if gewaehlt < alle_ueberall:
        return "info", text + f"Hier sind es sogar weniger: mit allen Items {_faktor(alle_ueberall, gewaehlt)} davon."
    return "warning", text + f"**Das ist {_faktor(gewaehlt, alle_ueberall)} der Knoten mit allen Items.**"


# ----------------------------------------------------------------------------------- Experiment 4: Reihenfolge, Gleichstand

def verdict_reihenfolge(fest_kurz: dict, fest_lang: dict, kl_kurz: dict, kl_lang: dict) -> tuple[str, str]:
    text = (f"**3×20, feste Folge:** {fmt_knoten(fest_kurz)} Knoten mit der kurzen Seite zuerst, "
            f"{fmt_knoten(fest_lang)} mit der langen. **Die kleinste Liste** braucht {fmt_knoten(kl_kurz)} bzw. "
            f"{fmt_knoten(kl_lang)}. ")
    if fest_kurz["knoten"] == fest_lang["knoten"] and not (fest_kurz["abbruch"] or fest_lang["abbruch"]):
        return "info", text + "Zwischen diesen zwei Nummerierungen hat die feste Folge dieselbe Knotenzahl."
    return "success", text + "Die feste Reihenfolge ist selbst eine Regel, und ihre Güte hängt an der Nummerierung."


def verdict_gleichstand(name: str, klein: int, gross: int, seed_wert: int, seed: int, vorgerechnet: list[int]) -> tuple[str, str]:
    """`vorgerechnet`: Knoten mit zufälligem Gleichstand über die festen Zufalls-Seeds 1 bis m."""
    unter = sum(w < klein for w in vorgerechnet)
    m = len(vorgerechnet)
    werte = [klein, gross, seed_wert]
    text = (f"**{name}, kleinste Liste:** Gleichstand kleinste Nummer {fmt_int(klein)}, größte Nummer {fmt_int(gross)}, "
            f"zufällig mit Zufalls-Seed {seed} {fmt_int(seed_wert)} Knoten. ")
    if len(set(werte)) == 1 and len(set(vorgerechnet + werte)) == 1:
        return "info", text + "Mit dieser Nummerierung und diesen Zufalls-Seeds haben alle Gleichstandsregeln dieselbe Knotenzahl."
    if unter == m:
        return "warning", text + (f"**Alle {m} vorgerechneten Zufalls-Seeds liegen unter der Regel „kleinste Nummer“.** "
                                  "Die Nummernregel ist hier nicht die beste Wahl.")
    if unter == 0:
        return "info", text + (f"Keiner der {m} vorgerechneten Zufalls-Seeds liegt unter der Regel „kleinste Nummer“ "
                               "(mit anderen Zufalls-Seeds kann das vorkommen).")
    return "info", text + (f"{unter} von {m} vorgerechneten Zufalls-Seeds liegen unter der Regel „kleinste Nummer“, "
                           f"{m - unter} nicht darunter.")


# ------------------------------------------------------------------------------------------------ Experiment 5: Kosten

def verdict_kosten(name: str, werte: dict, variante: str, variante_name: str, c: float | None) -> tuple[str, str]:
    """`werte`: Variante -> {"knoten", "updates", "gelesen"} (dazu "abbruch" oder "abbrueche"); `c`: siehe `c_stern`."""
    w = werte[variante]
    fest = werte["fest"]
    ganz = werte["kleinste"]
    text = f"**{name}, {variante_name}:** {fmt_int(w['knoten'])} Knoten, {fmt_int(w['updates'])} Aushängungen, {fmt_int(w['gelesen'])} gelesene Längen. "
    mehr = ""
    if variante == "ab1" and w["knoten"] > ganz["knoten"]:
        mehr = (f" Der Abbruch bei der ersten Liste mit höchstens 1 braucht dafür mehr Knoten als die ganze Liste "
                f"({fmt_int(ganz['knoten'])}).")
    if variante == "ab0":
        mehr = (" Der Abbruch bei 0 ist umsonst: derselbe Baum wie mit der ganzen Liste."
                if w["knoten"] == ganz["knoten"] else " Hier ändert der Abbruch bei 0 die Knotenzahl.")
    if c is None:
        abbr = fest.get("abbrueche") or int(bool(fest.get("abbruch")))
        if abbr:
            ratio = w["gelesen"] / w["updates"] if w["updates"] else 0.0
            return "info", text + (f"Die feste Folge kommt {abbr}-mal nicht ans Ende; ein Gleichstandspreis c* gibt es dafür "
                                   f"nicht. Je Aushängung werden {fmt_dec(ratio)} Längen gelesen.") + mehr
        return "info", text + "Hier spart die Variante keine Aushängungen gegen die feste Folge; ein c* gibt es nicht." + mehr
    return "success", text + (f"**Die feste Folge zöge erst gleich, wenn eine gelesene Länge mehr als {fmt_dec(c)} "
                              "Aushängungen kostete.** Was eine Länge kostet, ist hier nicht gemessen.") + mehr


# --------------------------------------------------------------------------------------- Experiment 6: zwei Aufgaben

def fokus_lage(e: dict) -> str:
    """Liegt die kürzeste Liste (A zuerst nummeriert) auf einer der Blockreihenfolgen? "eine", "unter", "zwischen", "ueber"."""
    k, x, y = (e["laeufe"][n]["knoten"] for n in ("kleinste A", "blockweise A", "blockweise B"))
    if k in (x, y):
        return "eine"
    if k < min(x, y):
        return "unter"
    return "ueber" if k > max(x, y) else "zwischen"


def verdict_fokus(name: str, e: dict, regel: str, zuerst: str) -> tuple[str, str]:
    """`e`: Ergebnis von `itw_laeufe.fokus` (sechs Läufe, Teile allein, Blockformel)."""
    laeufe = e["laeufe"]
    gewaehlt = laeufe[f"{regel} {zuerst}"]
    for r in ("A", "B"):
        if not laeufe[f"blockweise {r}"]["abbruch"] and laeufe[f"blockweise {r}"]["knoten"] != e["formel"][r]:
            return "error", "Die blockweise Suche verletzt die Blockformel."
    getrennt = e["a"]["knoten"] + e["b"]["knoten"]
    ka, kb = laeufe["kleinste A"], laeufe["kleinste B"]
    regel_name = {"kleinste": "kleinste Liste", "blockweise": "blockweise", "fest": "feste Folge"}[regel]
    reihenfolge = ("A zuerst nummeriert" if regel != "blockweise" else f"erst Teil {zuerst}")
    text = f"**{name}, {regel_name}, {reihenfolge}:** {fmt_knoten(gewaehlt)} Knoten. "
    if regel != "blockweise":
        text = f"**{name}, {regel_name}, {zuerst} zuerst nummeriert:** {fmt_knoten(gewaehlt)} Knoten. "
    if ka["abbruch"] or kb["abbruch"]:
        return "warning", text + "Mindestens ein Lauf der kleinsten Liste bricht am Knotenbudget ab."
    text += f"Die Teile einzeln gelöst bräuchten zusammen {fmt_int(getrennt)}. "
    if ka["knoten"] != kb["knoten"]:
        gross, klein = max(ka["knoten"], kb["knoten"]), min(ka["knoten"], kb["knoten"])
        return "warning", text + (f"Mit der kleinsten Liste **entscheidet die Nummerierung**: A zuerst {fmt_int(ka['knoten'])}, "
                                  f"B zuerst {fmt_int(kb['knoten'])}; die größere Zahl ist {_faktor(gross, klein)} der kleineren.")
    lage = fokus_lage(e)
    bloecke = [laeufe["blockweise A"]["knoten"], laeufe["blockweise B"]["knoten"]]
    if lage == "ueber":
        return "warning", text + (f"Hier braucht die kleinste Liste mehr als jede Blockreihenfolge "
                                  f"({fmt_int(bloecke[0])} und {fmt_int(bloecke[1])}): Das Springen zwischen den Teilen schadet.")
    if lage == "unter":
        return "info", text + (f"Hier braucht die kleinste Liste weniger als jede Blockreihenfolge "
                               f"({fmt_int(bloecke[0])} und {fmt_int(bloecke[1])}): Das Springen zwischen den Teilen nützt.")
    if lage == "zwischen":
        return "info", text + (f"Die kleinste Liste liegt zwischen den beiden Blockreihenfolgen "
                               f"({fmt_int(bloecke[0])} und {fmt_int(bloecke[1])}).")
    if ka["knoten"] > min(bloecke):
        return "warning", text + (f"Die kleinste Liste verhält sich wie eine Blockreihenfolge, aber nicht wie die bessere "
                                  f"({fmt_int(min(bloecke))} gegen {fmt_int(ka['knoten'])}).")
    if bloecke[0] != bloecke[1]:
        return "success", text + (f"Die kleinste Liste wählt hier die bessere Blockreihenfolge "
                                  f"({fmt_int(min(bloecke))} gegen {fmt_int(max(bloecke))}).")
    return "info", text + "Beide Blockreihenfolgen kosten hier gleich viel; an der Reihenfolge der Blöcke liegt hier nichts."
