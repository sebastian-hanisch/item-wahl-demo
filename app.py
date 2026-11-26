"""Welches Item zuerst? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Algorithmus X wählt in jedem Zustand ein offenes Item. Sechs Experimente zerlegen diese Wahl: die Leiter an einer Handmatrix,
was an der kleinsten Liste wirkt, aus welcher Menge gewählt wird, Nummerierung, Gleichstand und Zufall, die Kosten des
Hinsehens und zwei unabhängige Aufgaben in einer Matrix. Kern: itw_core.py und die Einheiten in itw_wahl.py (Standardbibliothek).

Lauffähig mit: streamlit run app.py
"""

import json

import streamlit as st

import itw_aufgaben as A
import itw_constants as C
import itw_evaluation as E
import itw_laeufe as L
import itw_visualization as V
from itw_core import build_masks, is_exact_cover, solve
from itw_layout import dunkles_design, kopf_css
from itw_pdf_export import build_pdf
from itw_presets import (bounds, init_session_state_defaults, load_permalink_settings, randomize_seed, reset_step,
                         sidebar_presets, sync_query_params)
from itw_suche import STUFEN, aufzeichnung, leiter_lauf, suche
from itw_sudoku import sudoku
from itw_wahl import Rollen, pruefe_voraussetzung

st.set_page_config(page_title="Welches Item zuerst? – Sebastian Hanisch", layout="wide")

REPO = "https://github.com/sebastian-hanisch/"
PLOT = {"config": {"displayModeBar": False}}


@st.cache_data(show_spinner=False)
def messungen():
    return json.loads(C.MESSUNGEN_PATH.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def hand_stufen():
    """Je Stufe: Aufzeichnung aller Zustände, Lösungsmenge und Knotenzahl an der Handmatrix."""
    problem = A.handmatrix().problem
    out = {}
    for stufe in STUFEN:
        lauf = leiter_lauf(problem, stufe, store_limit=None)
        out[stufe] = (aufzeichnung(problem, stufe), frozenset(frozenset(s) for s in lauf.found), lauf.nodes)
    return out


@st.cache_data(show_spinner=False)
def leiter_werte(key):
    return L.leiter(A.aufgabe(key).problem)


@st.cache_data(show_spinner=False)
def raetsel_werte(seed, kombi):
    """Ein Sudoku live: Größen und die Läufe der gewählten Belegung, aller Items und nur der Zellen."""
    r = sudoku(seed)
    zellen = tuple(range(r.n_zellen))
    return {"vorgaben": r.vorgaben, "zellen": r.n_zellen,
            "voraussetzung": pruefe_voraussetzung(r.problem, zellen, r.klassen),
            "rollen": L.rollen_tabelle(r.problem, zellen, sorted({kombi, "AAA", "EEE"}))}


@st.cache_data(show_spinner=False)
def familien_werte(key, kombi):
    puzzle = A.aufgabe(key)
    eng = L.enge_menge(key, puzzle)
    return {"voraussetzung": pruefe_voraussetzung(puzzle.problem, eng, A.klassen_fuer(key, puzzle)),
            "optionen": puzzle.problem.n_options,
            "rollen": L.rollen_tabelle(puzzle.problem, eng, sorted({kombi, "AAA", "EEE"}))}


@st.cache_data(show_spinner=False)
def gegenbeispiel():
    """6 Damen, verzweigt nur nach den ersten drei Reihen: die Voraussetzung ist verletzt."""
    puzzle = A.aufgabe("q6")
    problem = puzzle.problem
    halbe = tuple(range(3))
    alle = (1 << problem.n_primary) - 1
    eng = suche(problem, Rollen(sum(1 << i for i in halbe), alle, alle))
    voll = suche(problem)
    return {"voraussetzung": pruefe_voraussetzung(problem, halbe, A.klassen_fuer("q6", puzzle)),
            "loesungen_eng": eng.solutions, "loesungen_voll": voll.solutions}


@st.cache_data(show_spinner=False)
def nummerierung_werte(seite):
    puzzle = A.aufgabe("p320" if seite == "kurz" else "p320z")
    kl = solve(puzzle.problem)
    out = {"kleinste": {"knoten": kl.nodes, "abbruch": False}}
    if seite == "kurz":
        fest = solve(puzzle.problem, rule="first")
        out["fest"] = {"knoten": fest.nodes, "abbruch": False}
    return out


@st.cache_data(show_spinner=False)
def gleichstand_werte(key, seed):
    problem = A.aufgabe(key).problem
    out = {"klein": L.gleichstand_lauf(problem, "klein"), "gross": L.gleichstand_lauf(problem, "gross"),
           "zufall": L.gleichstand_lauf(problem, "zufall", seed)}
    if key != "p320":
        out["item_ohne"] = L.zufall_lauf(problem, False, seed)["knoten"]
        out["item_mit"] = L.zufall_lauf(problem, True, seed)["knoten"]
    return out


@st.cache_data(show_spinner=False)
def kosten_werte(key):
    return L.kosten_eintrag(A.aufgabe(key).problem)


@st.cache_data(show_spinner=False)
def fokus_werte(a, b):
    return L.fokus(a, b, C.FOKUS_BUDGET)


def show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


def auswahl(label, key, options, labels, **kwargs):
    return st.selectbox(label, options, key=key, format_func=labels.__getitem__, **kwargs)


def knopfzeile(label, key, labels, **kwargs):
    return st.radio(label, list(labels), format_func=labels.__getitem__, key=key, horizontal=True, **kwargs)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in itw_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🎯 Welches Item zuerst?")
st.markdown(
    """
**Algorithmus X** sucht Auswahlen, in denen jedes Ding genau einmal vorkommt, und wählt in jedem Zustand **ein offenes
Item**, dessen Möglichkeiten er nacheinander probiert. Läuft die Suche zu Ende, sind die Lösungen bei jeder zulässigen Wahl
dieselben; die Zahl der **Knoten** kann sich ändern. Hier wird die Wahl in ihre Teile zerlegt: Welcher spart Knoten, aus welcher
Menge muss man wählen, was kostet das Hinsehen, und wo irrt die **kleinste Liste**?

Weiter unten: sechs **🔬 Experimente**, der Abschnitt **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische
Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/welches-feld-zuerst-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Beim Sudoku oder bei einem Legerätsel sucht ein Programm eine Auswahl, in der jedes geforderte Ding genau einmal vorkommt. Dazu nimmt es immer wieder **ein offenes Ding** (Item) und probiert, was dafür noch passt. Läuft die Suche zu Ende, ändert die Wahl die Lösungen nicht, solange sie eine Voraussetzung einhält; sie kann aber die Zahl der Suchschritte ändern. Die Demo zerlegt diese Wahl: nachsehen, ob für ein Ding **keine** Möglichkeit bleibt, dann, ob für eines **nur noch eine** bleibt, und erst sonst raten, etwa dort, wo am wenigsten passt. Was davon Schritte spart, hängt an der Aufgabe und an der Nummerierung. Gezählt werden Suchschritte, keine Sekunden, und nur an den Aufgaben dieser Demo.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/welches-feld-zuerst-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Wahl", expanded=True):
    st.markdown(
        f"""
**Items** sind die Dinge, **Optionen** die zulässigen Einzelentscheidungen (so nennt es Knuth; OR-Texte führen Items als
**Zeilen** und Optionen als **Spalten** einer 0/1-Matrix). **Primäre** Items müssen genau einmal vorkommen, **sekundäre**
höchstens einmal. Wie die Suche arbeitet, zeigt die Demo
[Algorithmus X und Dancing Links]({REPO}algorithmus-x-demo); hier geht es nur um die Zeile „ein offenes Item wählen“.

Die Wahl hat drei **Rollen**, und jede kann ihre eigene Menge primärer Items haben:

1. **leer:** vorher nachsehen, ob eine Liste **leer** ist (dann ist es eine Sackgasse),
2. **Einer:** eine Liste mit **genau einer Option** sofort nehmen (ein erzwungener Zug),
3. **verzweigen:** sonst nach einem Item der **Verzweigungsmenge** wählen.

**Gezählt werden Knoten** = gesetzte Optionen, ohne die Wurzel; **gelesen** = Listenlängen, die die Wahl ansieht.
Optionen werden in Nummernfolge probiert.
        """
    )
    st.markdown(
        """
| Wahl in dieser Demo | Was sie tut |
|---|---|
| **feste Folge** | immer das offene Item mit der kleinsten Nummer; die Nummern legen die Folge fest |
| **+ leere Liste** | dazu: hat irgendein Item eine leere Liste, endet der Zweig sofort |
| **+ Einer-Züge** | dazu: ein Item mit genau einer Option wird sofort genommen (kleinste Nummer) |
| **kleinste Liste** (Standardregel) | alle Listen ansehen, die kürzeste nehmen, Gleichstand: kleinste Nummer |
| **zufälliges Item** | ein beliebiges offenes Item (Zufallsfolge aus SplitMix64) |
| **blockweise** | kleinste Liste, aber erst ein Teil der Aufgabe ganz, dann der andere |
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.caption("Die Regler stehen direkt bei den Experimenten.")

# --- Experiment 1: eine Matrix, vier Wahlen ----------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Eine Matrix, vier Wahlen")
st.markdown("Sechs Items a bis f, acht Optionen. Die vier Stufen schalten der Reihe nach eine Prüfung dazu.")
col_stufe, col_step = st.columns([2, 2])
with col_stufe:
    stufe = knopfzeile("Stufe der Wahl", "e1_stufe", C.STUFEN_LABELS, on_change=reset_step)
stufen_daten = hand_stufen()
record = stufen_daten[stufe][0]
n_frames = len(record.frames)
if st.session_state["e1_step"] > n_frames:
    st.session_state["e1_step"] = n_frames
with col_step:
    # Obergrenze je Stufe (mindestens 4 Zustände, also nie gleich der Untergrenze)
    step = st.slider("Zustand", bounds("e1_step")[0], n_frames, key="e1_step",
                     help="Zustände in der Reihenfolge, in der die Suche sie erreicht.")
frame = record.frames[step - 1]
hand_puzzle = A.handmatrix()
masks = build_masks(hand_puzzle.problem)
gesetzt = V.selection_text(frame.chosen)
if frame.kind == "solution":
    was = f"Alle Items sind belegt: **Lösung** {gesetzt}."
else:
    item = hand_puzzle.problem.items[frame.item]
    grund = {"leer": "weil seine Liste leer ist", "einer": "weil seine Liste genau eine Option hat (Einer-Zug)",
             "kleinste": "weil seine Liste die kürzeste ist (Gleichstand: kleinste Nummer)",
             "nummer": "weil es die kleinste offene Nummer hat"}[frame.grund]
    if frame.kind == "dead":
        was = f"Gewählt wird Item **{item}**, {grund}: **Sackgasse**, die Suche geht zurück."
    else:
        optionen = ", ".join(f"O{o + 1}" for o in frame.options)
        wort = "erzwungen" if len(frame.options) == 1 else "Verzweigung"
        was = f"Gewählt wird Item **{item}**, {grund}; Optionen {optionen}: **{wort}**."
st.markdown(f"**Zustand {frame.number} von {n_frames}** (Stufe „{C.STUFEN_LABELS[stufe]}“), Tiefe {frame.depth}, gesetzt "
            f"{gesetzt}. {was}")
st.plotly_chart(V.build_matrix(hand_puzzle, frame, masks), width="stretch", key=f"e1_matrix_{stufe}_{step}", **PLOT)
st.caption("Dunkelgrün: gesetzt; blau: noch wählbar; grau: gestrichen. Unter jedem Item die Länge seiner Liste, ✓ = "
           "gedeckt; der orange Rahmen ist das in diesem Zustand gewählte Item.")
records = [stufen_daten[s][0] for s in STUFEN]
breite, tiefe = V.tree_extent(records)
st.markdown("**Die vier Suchbäume im selben Maßstab** (blass: noch nicht erreicht; Rand: Zustand der gewählten Stufe)")
for spalte, s in zip(st.columns(4), STUFEN):
    with spalte:
        knoten = stufen_daten[s][2]
        st.markdown(f"**{C.STUFEN_LABELS[s]}**: {knoten} Knoten" + (" (gewählt)" if s == stufe else ""))
        st.plotly_chart(V.build_tree(stufen_daten[s][0], frame.number if s == stufe else len(stufen_daten[s][0].frames),
                                     breite, tiefe, legend=False), width="stretch", key=f"e1_tree_{s}_{stufe}_{step}", **PLOT)
st.caption("Farben: rot Sackgasse, gelb erzwungen, blau Verzweigung, grün Lösung. Beschriftet ist die Option, die zum Zustand führt.")

zeilen = []
for nummer, f in enumerate(record.frames, start=1):
    item = "—" if f.item is None else f"{hand_puzzle.problem.items[f.item]} ({f.length})"
    zeilen.append((str(nummer), str(f.depth), item, V.GRUND_LABELS.get(f.grund, "—") if f.item is not None else "—",
                   V.KIND_LABELS[f.kind], "Start" if f.via is None else f"O{f.via + 1}"))
with st.expander("Ablauf als Tabelle (alle Zustände der gewählten Stufe)"):
    st.dataframe([{"Zustand": z[0], "Tiefe": z[1], "gewähltes Item (Länge)": z[2], "Grund": z[3], "Fall": z[4],
                   "hierher mit": z[5]} for z in zeilen], hide_index=True, width="stretch")

hand_verdict = E.verdict_hand({s: stufen_daten[s][2] for s in STUFEN}, {s: stufen_daten[s][1] for s in STUFEN})
show(hand_verdict)
loesungen = [sorted(s) for s in sorted(stufen_daten["kleinste"][1], key=sorted)]
if any(not is_exact_cover(hand_puzzle.problem, s) for s in loesungen):
    st.error("Prüfung fehlgeschlagen: eine angezeigte Lösung ist keine exakte Überdeckung.")
if st.button("PDF mit Ablauf und Lösungen erstellen", key="pdf_button"):
    pdf_zeilen = [(z[0], z[1], z[2], z[3], z[4], z[5]) for z in zeilen]
    solution_lines = [" + ".join(V.option_label(hand_puzzle, o) for o in s) for s in loesungen]
    st.session_state["pdf"] = (stufe, build_pdf("Welches Item zuerst? Die Handmatrix", C.STUFEN_LABELS[stufe], hand_verdict[1],
                                                pdf_zeilen, solution_lines))
if st.session_state.get("pdf", (None, None))[0] == stufe:
    st.download_button("PDF herunterladen", st.session_state["pdf"][1], file_name="item-wahl-handmatrix.pdf",
                       mime="application/pdf", key="pdf_download")

st.markdown("---")

# --- Experiment 2: was wirkt? ------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2 (Kernfrage): Was an der Wahl spart Knoten?")
st.markdown(
    "**Welches Item kommt als Nächstes, und was davon spart Knoten?** Die Leiter schaltet in dieser Reihenfolge zu: erst die "
    "Prüfung auf leere Listen, dann die Einer-Züge (beide über alle primären Items, die Folge bleibt fest), zuletzt die Wahl "
    "der kürzesten Liste. Welchen Anteil eine Stufe bekommt, hängt an dieser Reihenfolge des Zuschaltens. Beim Pentomino sind "
    "die Felder mit der kurzen Seite zuerst nummeriert, und das V-Teil hat nur eine Lage; was dort mehr spart, die Prüfungen "
    "oder die letzte Stufe, gilt für dieses Modell und diese Nummerierung."
)
e2 = auswahl("Aufgabe", "e2", C.E2_TASKS, C.TASK_LABELS)
daten = messungen()
if e2 == "sudoku":
    eintraege = list(daten["sudoku"].values())
    mediane = E.sudoku_mediane(eintraege)
    mediane_ziffern = E.sudoku_mediane(list(daten["sudoku_ziffern_zuerst"].values()))
    links, rechts = st.columns(2)
    with links:
        st.plotly_chart(V.build_sudoku_leiter(mediane, "median"), width="stretch", key="e2_chart_sudoku_knoten", **PLOT)
    with rechts:
        st.plotly_chart(V.build_sudoku_leiter(mediane, "gelesen"), width="stretch", key="e2_chart_sudoku_gelesen", **PLOT)
    st.caption(f"Vorgerechnet (tools/itw_make_messungen.py): {len(eintraege)} minimale Rätsel aus einem eigenen Erzeuger "
               f"(Zufalls-Seeds 1 bis {len(eintraege)}; seine Eindeutigkeitsprüfung nutzt selbst die kürzeste Liste). Knotenbudget "
               f"{E.fmt_int(L.SUDOKU_BUDGET)} je Stufe und Rätsel; ein Abbruch zählt mit dem Budget. Diagramme: Zellen zuerst "
               f"nummeriert; die Mediane hängen an der Nummerierung. Mit den Zellen zuerst ohne jede Verzweigung "
               f"(Knoten = offene Zellen): mit Einer-Zügen bei fester Folge {mediane['fest+leer+einer']['ohne_verzweigung']}, "
               f"mit der kleinsten Liste {mediane['kleinste']['ohne_verzweigung']} von {len(eintraege)} Rätseln.")
    show(E.verdict_sudoku_leiter(mediane, len(eintraege), mediane_ziffern))
elif e2 == "p610":
    werte = daten["leiter"][e2]
    st.plotly_chart(V.build_leiter(werte), width="stretch", key="e2_chart_p610", **PLOT)
    st.dataframe(V.leiter_tabelle(werte), hide_index=True, width="stretch")
    st.caption("Vorgerechnet (tools/itw_make_messungen.py), nur die beiden Enden der Leiter.")
    show(E.verdict_enden(C.TASK_LABELS[e2], werte))
else:
    if e2 in C.E2_FROZEN:
        werte = daten["leiter"][e2]
    else:
        with st.spinner("Vier vollständige Suchen (wenige Sekunden, je nach Rechner) ..."):
            werte = leiter_werte(e2)
    links, rechts = st.columns(2)
    with links:
        st.plotly_chart(V.build_leiter(werte, "knoten"), width="stretch", key=f"e2_chart_{e2}_knoten", **PLOT)
    with rechts:
        st.plotly_chart(V.build_leiter(werte, "gelesen"), width="stretch", key=f"e2_chart_{e2}_gelesen", **PLOT)
    st.dataframe(V.leiter_tabelle(werte), hide_index=True, width="stretch")
    if e2 in C.E2_FROZEN:
        st.caption("Vorgerechnet (tools/itw_make_messungen.py): die Suche dauert hier länger.")
    show(E.verdict_leiter(C.TASK_LABELS[e2].replace(" (vorgerechnet)", ""), werte))
faktoren = E.faktoren_fest_kleinste(daten["leiter"])
st.caption(E.vergleichssatz(faktoren) + " Die Einstiegsdemo "
           f"[Algorithmus X und Dancing Links]({REPO}algorithmus-x-demo) nennt für ihre eigenen 18 Aufgaben (kleine Bretter, "
           "Dominos, Damen bis 10 und das 3×20, dort als Auswahlen samt der leeren gezählt) das 1,00- bis 2,16-Fache: eine andere "
           "Aufgabenmenge, die bei den Damen und den Pentominos früher endet.")

st.markdown("---")

# --- Experiment 3: aus welcher Menge? ----------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Aus welcher Menge?")
st.markdown(
    "Jede Rolle bekommt entweder **alle primären Items** oder nur die **enge Menge**: beim Sudoku die Zellen, bei den Damen "
    "die Reihen, beim Pentomino die Felder. Nach einer engen Menge zu **verzweigen** ist sicher, wenn gilt: Sind alle "
    "Items der Menge gedeckt, sind alle primären gedeckt. Die Prüfungen auf leere und einelementige Listen verlieren "
    "dagegen nie eine Lösung, solange sie nur primäre Items ansehen, egal welche davon."
)
col_z, col_l, col_e = st.columns(3)
with col_z:
    e3_zweig = knopfzeile("verzweigen", "e3_zweig", C.MENGEN)
with col_l:
    e3_leer = knopfzeile("leere Liste suchen", "e3_leer", C.MENGEN)
with col_e:
    e3_eins = knopfzeile("Einer nehmen", "e3_eins", C.MENGEN)
kombi = "".join("E" if v == "eng" else "A" for v in (e3_zweig, e3_leer, e3_eins))

st.markdown("**Teil a: Sudoku** (eng = nur die Zellen; die Zellen sind zuerst nummeriert, bei gleich langen Listen gewinnt "
            "also eine Zelle)")
alle_raetsel = list(daten["sudoku"].values())
vergleich = E.sudoku_rollen_vergleich(alle_raetsel, kombi)
vergleich_ziffern = E.sudoku_rollen_vergleich(list(daten["sudoku_ziffern_zuerst"].values()), kombi)
kombi_namen = {k: E.kombi_text(k, "Zellen") for k in L.ROLLEN_KOMBIS}
st.plotly_chart(V.build_rollen({k: E.sudoku_rollen_vergleich(alle_raetsel, k)["median"] for k in L.ROLLEN_KOMBIS},
                               kombi_namen, kombi), width="stretch", key=f"e3_sudoku_balken_{kombi}", **PLOT)
st.caption("Median der Knoten über die 40 Rätsel je Belegung, Zellen zuerst nummeriert (vorgerechnet). Orange: Ihre Belegung, "
           "grün: alle Items. Das Urteil darunter nennt zum Vergleich dieselben Rätsel mit den Ziffern-Items zuerst und den "
           "Zellen zuletzt (ebenfalls vorgerechnet). Der Regler, die Kennzahlen und die Tabelle darunter gelten für die Zellen "
           "zuerst.")
show(E.verdict_sudoku_menge(vergleich, kombi, vergleich_ziffern))
e3_raetsel = st.slider("Einzelnes Rätsel (Zufalls-Seed)", *bounds("e3_raetsel"), key="e3_raetsel",
                       help="Dasselbe Rätsel wird live erzeugt und gelöst.")
with st.spinner("Erzeuge und löse das Rätsel (wenige Sekunden, je nach Rechner) ..."):
    einzel = raetsel_werte(e3_raetsel, kombi)
if not einzel["voraussetzung"]:
    st.error("Gesperrt: die enge Menge sichert nicht, dass alle primären Items gedeckt werden.")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Vorgaben / offene Zellen", f"{einzel['vorgaben']} / {einzel['zellen']}")
k2.metric("Knoten, Ihre Belegung", E.fmt_int(einzel["rollen"][kombi]["knoten"]))
k3.metric("Knoten, alle Items", E.fmt_int(einzel["rollen"]["AAA"]["knoten"]))
k4.metric("Knoten, nur Zellen in allen Rollen", E.fmt_int(einzel["rollen"]["EEE"]["knoten"]))
st.markdown(f"Die Leiter an diesem Rätsel (vorgerechnet; Budget je Stufe {E.fmt_int(L.SUDOKU_BUDGET)} Knoten):")
st.dataframe(V.leiter_tabelle(daten["sudoku"][str(e3_raetsel)]["leiter"]), hide_index=True, width="stretch")

st.markdown("**Teil b: Damen und Pentomino 3×20** (Rollen wie oben)")
e3_familie = auswahl("Aufgabe", "e3_familie", C.E3_FAMILIEN, C.TASK_LABELS)
eng_name = C.E3_ENG_NAME[e3_familie[0]]
with st.spinner("Drei vollständige Suchen (wenige Sekunden, je nach Rechner) ..."):
    familie = familien_werte(e3_familie, kombi)
if not familie["voraussetzung"]:
    st.error("Gesperrt: die enge Menge sichert nicht, dass alle primären Items gedeckt werden.")
rollen = familie["rollen"]
b1, b2, b3 = st.columns(3)
b1.metric("Knoten, Ihre Belegung", E.fmt_int(rollen[kombi]["knoten"]))
b2.metric("Knoten, alle Items", E.fmt_int(rollen["AAA"]["knoten"]))
b3.metric(f"Knoten, nur {eng_name} in allen Rollen", E.fmt_int(rollen["EEE"]["knoten"]))
show(E.verdict_menge(C.TASK_LABELS[e3_familie], eng_name, kombi, rollen[kombi]["knoten"], rollen["EEE"]["knoten"],
                     rollen["AAA"]["knoten"], len({v["loesungen"] for v in rollen.values()}) == 1))
if e3_familie == "p320g":
    st.caption(f"Hier fehlen die Lagen, die ein freies Gebiet hinterlassen, das nicht in Fünfer aufgeht ({E.fmt_int(familie['optionen'])} "
               f"statt 1 182 Optionen). Das Streichen ändert die Matrix und gehört zu [Modellieren]({REPO}ueberdeckung-modellieren-demo); "
               "hier zeigt es, dass die Frage der Menge am Modell hängt.")
teile = daten["nur_teile"]
st.caption(f"Dürfen **Verzweigung und beide Prüfungen** nur die zwölf **Teile** ansehen, ist das erlaubt, aber teuer: Mit der "
           f"vollen Optionsmenge brechen 3×20 und 4×15 nach {E.fmt_int(L.GROSSES_BUDGET)} Knoten ab (vorgerechnet; gefunden bis "
           f"dahin {teile['p320']['loesungen']} bzw. {teile['p415']['loesungen']} Lösungen). Mit gestrichenen Optionen endet "
           f"dieselbe Wahl beim 3×20 nach {E.fmt_int(teile['p320g']['knoten'])} Knoten.")
latein = daten["latein"]
st.caption("Lateinische Quadrate mit 60 % leeren Feldern, nur bis zur ersten Lösung, je 20 (vorgerechnet; eng = Zellen, Zellen "
           "zuerst nummeriert; eine andere Nummerierung ist hier nicht gemessen): "
           + "; ".join(f"n = {n}: nur Zellen in allen Rollen Median {E.fmt_med(v['ZZZ']['median'])}, größter "
                       f"{E.fmt_int(v['ZZZ']['max'])}, {v['ZZZ']['abbrueche']} Abbrüche bei {E.fmt_int(2_000_000)}; alle Items "
                       f"Median {E.fmt_med(v['AAA']['median'])}, größter {E.fmt_int(v['AAA']['max'])}"
                       for n, v in latein.items()) + ".")
with st.expander("Was passiert, wenn die Voraussetzung verletzt ist? (6 Damen)"):
    g = gegenbeispiel()
    st.markdown(f"Verzweigen nur nach den **ersten drei** Reihen von 6 Damen: Die Prüfung sagt "
                f"**{'erfüllt' if g['voraussetzung'] else 'nicht erfüllt'}**, und die Suche findet **{g['loesungen_eng']} statt "
                f"{g['loesungen_voll']} Lösungen** (die Prüfungen sehen hier alle Items; sind die drei Reihen belegt, führt "
                "nur noch ein Einer-Zug weiter, und wo keiner da ist, wird der Zweig verworfen). Die Demo bietet deshalb nur "
                "Mengen an, die die Voraussetzung erfüllen.")

st.markdown("---")

# --- Experiment 4: Reihenfolge, Gleichstand, Zufall -------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Reihenfolge, Gleichstand und Zufall")
st.markdown("**Teil a: Die feste Folge ist selbst eine Regel.** Beim 3×20 (V in einer Lage) werden die Felder entweder "
            "spaltenweise (die kurze Seite zuerst) oder zeilenweise (die lange Seite zuerst) nummeriert. Die Aufgabe hat in "
            "beiden Fällen dieselben Lösungen; wer vorher am Knotenbudget abbricht, findet sie nicht.")
e4_num = knopfzeile("Nummerierung der Felder", "e4_num", C.NUMMERIERUNGEN)
reihenfolge = daten["reihenfolge"]
with st.spinner("Suche läuft (wenige Sekunden, je nach Rechner) ..."):
    gewaehlt = nummerierung_werte(e4_num)
fest = gewaehlt.get("fest", reihenfolge["v_fest lang fest"])
n1, n2 = st.columns(2)
n1.metric("Knoten, feste Folge" + ("" if "fest" in gewaehlt else " (vorgerechnet)"), E.fmt_knoten(fest))
n2.metric("Knoten, kleinste Liste", E.fmt_knoten(gewaehlt["kleinste"]))
show(E.verdict_reihenfolge(reihenfolge["v_fest kurz fest"], reihenfolge["v_fest lang fest"],
                           reihenfolge["v_fest kurz kleinste"], reihenfolge["v_fest lang kleinste"]))
frei = reihenfolge["v_frei kurz fest"]["knoten"]
st.caption(f"Die Abbruchgrenze der langen Seite ist {E.fmt_int(L.GROSSES_BUDGET)} Knoten (vorgerechnet); bis dahin ist keine "
           f"Lösung gefunden. Vergleich nach außen: Mit allen vier Lagen von V braucht die feste Folge mit kurzer Seite zuerst "
           f"{E.fmt_int(frei)} Knoten, mit der Wurzel gezählt {E.fmt_int(frei + 1)}. Diese Zahl wird Knuth für die "
           "Anordnung 20×3 zugeschrieben (TAOCP, Vorabheft zu Dancing Links, 2019; nicht eingesehen, die Übereinstimmung "
           "ist also nicht geprüft).")

st.markdown("**Teil b: Gleichstand und zufälliges Item.** Der Zufalls-Seed speist die zufälligen Wahlen (SplitMix64).")
c1, c2, c3 = st.columns([2, 1.4, 1.2])
with c1:
    e4_task = auswahl("Aufgabe", "e4_task", C.E4_TASKS, C.TASK_LABELS)
with c2:
    e4_seed = st.number_input("Zufalls-Seed", *bounds("e4_seed"), key="e4_seed", step=1)
with c3:
    st.button("🎲 Neuer Zufalls-Seed", key="seed_button", on_click=randomize_seed)
e4_seed = int(e4_seed)
with st.spinner("Mehrere vollständige Suchen (wenige Sekunden, je nach Rechner) ..."):
    gl = gleichstand_werte(e4_task, e4_seed)
vor_g = daten["gleichstand"][e4_task]
vor_z = daten["zufall"][e4_task]
tabelle = [("kleinste Liste, Gleichstand kleinste Nummer", E.fmt_int(gl["klein"])),
           ("kleinste Liste, Gleichstand größte Nummer", E.fmt_int(gl["gross"])),
           (f"kleinste Liste, Gleichstand zufällig (Zufalls-Seed {e4_seed})", E.fmt_int(gl["zufall"]))]
if e4_task == "p320":
    for name, schluessel in (("zufälliges Item ohne Prüfung", "ohne"), ("zufälliges Item mit Leer- und Einer-Prüfung", "mit")):
        z = vor_z[schluessel]
        tabelle.append((name, f"{z['abbrueche']} von {len(z['knoten'])} Zufalls-Seeds über {E.fmt_int(vor_z['budget'])} (vorgerechnet)"))
else:
    tabelle += [(f"zufälliges Item ohne Prüfung (Zufalls-Seed {e4_seed})", E.fmt_int(gl["item_ohne"])),
                (f"zufälliges Item mit Leer- und Einer-Prüfung (Zufalls-Seed {e4_seed})", E.fmt_int(gl["item_mit"]))]
st.dataframe([{"Wahl": a, "Knoten": b} for a, b in tabelle], hide_index=True, width="stretch")
zeilen4 = [(f"kleinste Liste, zufälliger Gleichstand (Zufalls-Seeds 1 bis {len(vor_g['zufall'])}, vorgerechnet)", vor_g["zufall"],
            [("kleinste Nummer", gl["klein"], "#222222"), ("größte Nummer", gl["gross"], "#b07aa1"),
             ("Ihr Zufalls-Seed", gl["zufall"], C.COLOR_ITEM)])]
if e4_task != "p320":
    zeilen4.append((f"zufälliges Item mit Leer- und Einer-Prüfung (Zufalls-Seeds 1 bis {len(vor_z['mit']['knoten'])}, vorgerechnet)",
                    vor_z["mit"]["knoten"], [("kleinste Liste", vor_z["kleinste"], "#222222"),
                                             ("Ihr Zufalls-Seed", gl["item_mit"], C.COLOR_ITEM)]))
st.plotly_chart(V.build_streuung(zeilen4), width="stretch", key=f"e4_streuung_{e4_task}_{e4_seed}", **PLOT)
show(E.verdict_gleichstand(C.TASK_LABELS[e4_task], gl["klein"], gl["gross"], gl["zufall"], e4_seed, vor_g["zufall"]))
if e4_task.startswith("q"):
    st.caption("Bei den Damen geben kleinste und größte Nummer zwingend dieselbe Knotenzahl: Spiegelt man das Brett an der "
               "Nebendiagonalen, wird aus Item i das Item 2n − 1 − i (Reihen und Spalten tauschen die Rollen), und jede "
               "Dame bleibt eine Dame auf derselben Art von Diagonale. Das setzt voraus, dass der Gleichstand auch zwischen "
               "mehreren Einer-Listen gilt, wie hier.")
sud = daten["gleichstand"]["sudoku"]
st.caption(f"Sudoku (die 40 Rätsel, je Rätsel, Zellen zuerst nummeriert): Knoten mit größter durch kleinste Nummer im Median {E.fmt_dec(sud['median'])}, "
           f"Spanne {E.fmt_dec(sud['min'])} bis {E.fmt_dec(sud['max'])}.")

st.markdown("---")

# --- Experiment 5: Kosten ----------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Was kostet das Hinsehen?")
st.markdown(
    "Die kleinste Liste muss Listenlängen **lesen**, die feste Folge nicht. Gezählt in Dancing Links: **Aushängungen** "
    "(Knuths „Updates“: je aus einer Liste entfernter Eintrag 1, je gedecktes Item 1) und **gelesene Längen**. Beide werden "
    "**nicht addiert**; **c*** ist der Preis in Aushängungen, ab dem eine gelesene Länge so teuer wäre, dass die feste Folge "
    "bei Aushängungen + c · gelesen gleichzieht: c* = (Aushängungen der festen Folge − Aushängungen hier) / gelesen."
)
t1, t2 = st.columns([1.4, 2.6])
with t1:
    e5_task = auswahl("Aufgabe", "e5_task", C.E5_TASKS, C.E5_LABELS)
with t2:
    e5_abbruch = knopfzeile("Die kleinste Liste hört auf zu lesen", "e5_abbruch", C.ABBRUCH)
if e5_task in C.E5_FROZEN:
    kw = daten["kosten"][e5_task]
else:
    with st.spinner("Vier Suchen mit Dancing Links (wenige Sekunden, je nach Rechner) ..."):
        kw = kosten_werte(e5_task)
variante = C.ABBRUCH_VARIANTE[e5_abbruch]
st.plotly_chart(V.build_kosten(kw, variante), width="stretch", key=f"e5_{e5_task}_{variante}", **PLOT)
c_werte = {v: L.c_stern(kw, v) for v in ("kleinste", "ab0", "ab1")}
st.dataframe(V.kosten_tabelle(kw, c_werte), hide_index=True, width="stretch")
if e5_task == "sudoku":
    ab1 = kw["ab1_gegen_kleinste"]
    st.caption(f"Summen über die 40 Rätsel, Zellen zuerst nummeriert (vorgerechnet); die feste Folge bricht in {kw['fest']['abbrueche']} Rätseln bei "
               f"{E.fmt_int(L.SUDOKU_BUDGET)} Knoten ab, ihre Zahlen sind Untergrenzen. Je Rätsel im Median braucht „Abbruch bei "
               f"höchstens 1“ das {E.fmt_dec(ab1['knoten'], 3)}-Fache der Knoten und liest das {E.fmt_dec(ab1['gelesen'])}-Fache "
               "der Längen der ganzen Liste.")
elif e5_task in C.E5_FROZEN:
    st.caption("Vorgerechnet (tools/itw_make_messungen.py).")
show(E.verdict_kosten(C.E5_LABELS[e5_task].replace(" (vorgerechnet)", ""), kw, variante, C.VARIANTEN_LABELS[variante],
                      c_werte[variante]))
st.caption("Was eine gelesene Länge in Speicherzugriffen kostet, ist hier nicht gemessen, und Zeiten werden nicht verglichen: "
           "Sie würden nur etwas über Python sagen. Ein Programm, das die Listen nach Längen sortiert hält, läse anders "
           "(hier nicht gebaut).")

st.markdown("---")

# --- Experiment 6: zwei Aufgaben in einer ------------------------------------------------------------------------------

st.subheader("🔬 Experiment 6: Zwei Aufgaben in einer Matrix – die Falle")
st.markdown(
    "Zwei Aufgaben ohne gemeinsame Items in einer Matrix (**direkte Summe**) sind unabhängig. Die Suche weiß das nicht. "
    "**Blockweise** löst erst einen Teil ganz, dann den anderen; dafür gilt für die Knoten exakt N(erst) + S(erst) · N(zweit) "
    "(N = Knoten des Teils allein, S = seine Lösungen)."
)
q1, q2 = st.columns(2)
with q1:
    e6_a = auswahl("Teil A", "e6_a", list(C.TEILE), C.TEILE)
with q2:
    e6_b = auswahl("Teil B", "e6_b", list(C.TEILE), C.TEILE)
q3, q4 = st.columns(2)
with q3:
    e6_regel = knopfzeile("Wahl", "e6_regel", C.FOKUS_REGELN)
with q4:
    e6_nummer = knopfzeile("Zuerst (Nummern bzw. Block)", "e6_nummer", C.FOKUS_ZUERST)
with st.spinner("Sechs Suchen (wenige Sekunden, je nach Rechner) ..."):
    fo = fokus_werte(e6_a, e6_b)
schluessel = f"{e6_regel} {e6_nummer}"
laeufe_namen = {f"{r} {z}": f"{C.FOKUS_REGELN[r].split(' (')[0]}, {z} zuerst" for r in C.FOKUS_REGELN for z in C.FOKUS_ZUERST}
st.plotly_chart(V.build_fokus(fo["laeufe"], laeufe_namen, schluessel), width="stretch", key=f"e6_{e6_a}_{e6_b}_{schluessel}",
                **PLOT)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Teil A allein: Knoten / Lösungen", f"{E.fmt_int(fo['a']['knoten'])} / {E.fmt_int(fo['a']['loesungen'])}")
m2.metric("Teil B allein: Knoten / Lösungen", f"{E.fmt_int(fo['b']['knoten'])} / {E.fmt_int(fo['b']['loesungen'])}")
m3.metric("Blockformel, erst A", E.fmt_int(fo["formel"]["A"]))
m4.metric("Blockformel, erst B", E.fmt_int(fo["formel"]["B"]))
st.caption("„A zuerst“ heißt bei kleinster Liste und fester Folge: die Items von A haben die kleineren Nummern (sie gewinnen "
           "den Gleichstand). Die blockweisen Läufe nummerieren A zuerst und wählen nur die Reihenfolge der Blöcke.")
show(E.verdict_fokus(f"{C.TEILE[e6_a].split(' (')[0]} + {C.TEILE[e6_b].split(' (')[0]}", fo, e6_regel, e6_nummer))
spring = daten["springen"]
summen = sum(f["summen"] for f in spring)
st.markdown(
    f"""
**Springt die kleinste Liste zwischen den Teilen?** An {E.fmt_int(summen)} Summen aus Zufallsaufgaben mit eingepflanzter
Lösung (vorgerechnet) liegt sie **{E.fmt_int(sum(f['eine'] for f in spring))}-mal** genau auf einer Blockreihenfolge,
**{E.fmt_int(sum(f['unter'] for f in spring))}-mal darunter** (Springen nützt), **{E.fmt_int(sum(f['zwischen'] for f in spring))}-mal
dazwischen** und **{E.fmt_int(sum(f['ueber'] for f in spring))}-mal darüber** (Springen schadet; höchstens das
{E.fmt_dec(max(f['max_zur_schlechteren'] for f in spring))}-Fache der schlechteren Reihenfolge).
"""
)
st.dataframe([{"Items je Teil": f["familie"][0], "Optionsgröße": f["familie"][1], "Optionen je Teil": f["familie"][2],
               "Summen": f["summen"], "eine Blockreihenfolge": f["eine"], "darunter": f["unter"], "dazwischen": f["zwischen"],
               "darüber": f["ueber"]} for f in spring], hide_index=True, width="stretch")
paare = daten["fokus"]
weitere = [paare["paare"][k] for k in paare["paare"]] + [paare["weitere"][k] for k in paare["weitere"]]
auf_block = sum(E.fokus_lage(e) == "eine" for e in weitere)
sudoku_block = sum(p["knoten"] in (p["ab"], p["ba"]) for p in paare["sudoku_paare"])
st.info(
    "🪤 **Falle: „Die kleinste Liste ist immer die beste Wahl und spart Größenordnungen.“** "
    f"Auf den Damen und Pentominos aus Experiment 2 (Pentomino-Felder mit der kurzen Seite zuerst) braucht die feste Folge nur "
    f"das {E.fmt_dec(min(faktoren.values()))}- bis {E.fmt_dec(max(faktoren.values()))}-Fache der Knoten der kleinsten Liste "
    "(beim Sudoku im Median und beim 3×20 mit der langen Seite zuerst sind es dagegen Größenordnungen). Auf Damen schlägt der "
    "zufällige Gleichstand die Nummernregel in allen "
    f"{sum(len(daten['gleichstand'][k]['zufall']) for k in ('q8', 'q10', 'q12'))} vorgerechneten Läufen "
    f"(8, 10 und 12 Damen), und bei 8 Damen + Domino 2×6 braucht die kleinste Liste "
    f"{E.fmt_int(paare['paare']['q8 dom26']['laeufe']['kleinste A']['knoten'])} Knoten, die feste Folge mit A zuerst "
    f"{E.fmt_int(paare['paare']['q8 dom26']['laeufe']['fest A']['knoten'])}. In "
    f"{auf_block + sudoku_block} von {len(weitere) + len(paare['sudoku_paare'])} ausgesuchten Summen aus Damen, Dominos, "
    "Brettern und Sudokus liegt die kleinste Liste (A zuerst nummeriert) genau auf einer der beiden Blockreihenfolgen, nicht "
    "unbedingt auf der besseren. **Auch die Gegenfalle gilt nicht:** Ohne kleinste Liste ist nicht alles hoffnungslos (3×20 mit kurzer Seite zuerst: "
    f"{E.fmt_int(reihenfolge['v_fest kurz fest']['knoten'])} Knoten), und nicht jede feste Folge ist brauchbar (lange Seite "
    f"zuerst: Abbruch nach {E.fmt_int(L.GROSSES_BUDGET)})."
)

st.markdown("---")

# --- Grenzen ----------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    f"""
| Annahme oder Grenze | Was daraus folgt | Wer setzt an |
|---|---|---|
| Alle Zahlen gelten für **diese Familien, Nummerierungen und Wahlregeln** | kein allgemeiner Satz über „die kleinste Liste ist besser“ | eigene Aufgaben nachmessen |
| **Knoten sind keine Laufzeit** | eine Wahl, die weniger Knoten braucht, kann je Knoten teurer sein (Experiment 5) | Datenstruktur: [Algorithmus X und Dancing Links]({REPO}algorithmus-x-demo) |
| Gewählt wird nur, **was als Nächstes kommt**; die Matrix bleibt gleich | Streichen, Symmetrie und sekundäre Items ändern die Matrix | [Modellieren]({REPO}ueberdeckung-modellieren-demo) |
| Einer-Züge sehen nur **einzelne** Listen mit einer Option | „naked pairs“ beim Sudoku sieht die Wahl nicht; stärkere Konsistenz ist nicht gebaut | [Verfahrenswahl: SAT, CP oder MIP]({REPO}verfahrenswahl-sat-cp-demo) |
| **Kein Lernen und keine Gewichte** | Regeln wie „sharp preference“ oder gewichtete Wahlen (Knuth zugeschrieben) sind nicht nachgebaut | [Variablenwahl nach Aktivität]({REPO}variablenwahl-sat-demo) |
| **Kein Gedächtnis, keine Zerlegung** | unabhängige Teile werden nicht erkannt | [Zählen mit Gedächtnis]({REPO}ueberdeckung-merken-demo) |
| **Keine Kosten** | mit Kosten je Option sucht man die billigste Lösung; die Wahl ist dann neu zu messen | [Set Partitioning mit Schranken]({REPO}gewichtete-ueberdeckung-demo) |
| Baumgrößen nur **gezählt**, nicht vorher geschätzt | für große Aufgaben braucht der Vergleich zweier Regeln eine Schätzung | [Knuth-Schätzer]({REPO}knuth-schaetzer-demo) |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/welches-feld-zuerst-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Items (was gedeckt werden soll) und Optionen (was man wählen kann; jede deckt einige Items). Gesucht sind die Auswahlen von Optionen, die jedes primäre Item genau einmal und jedes sekundäre höchstens einmal decken. Die Formeln beschreiben, welches offene Item die Suche in einem Zustand nimmt.

| Symbol | Bedeutung |
|---|---|
| $P$, $S$, $I = P \cup S$ | primäre Items, sekundäre Items, alle Items |
| $O_1, \dots, O_m$ | die Optionen, jede eine Menge von Items |
| $C$, $A$ | gedeckte Items und noch wählbare Optionen eines Zustands |
| $L_i$ | Liste des Items $i$: die wählbaren Optionen, die $i$ enthalten |
| $R_L$, $R_E$, $R_V$ | Items, die auf eine leere Liste geprüft werden, Items, die auf eine Liste mit einer Option geprüft werden, Items, nach denen verzweigt wird (alle drei Mengen enthalten nur primäre Items) |
| $i^*$ | das gewählte Item |
| $K_c$, $a_c$ | Klasse von Items und Zahl der Items, die jede Option aus dieser Klasse nimmt |
| $N$, $N_1$, $N_2$, $S_1$ | Knoten zusammen, Knoten von Teil 1 und Teil 2 allein, Zahl der Lösungen von Teil 1 (hier eine Zahl, nicht die Menge $S$) |
| $U$, $U_{\text{fest}}$, $G$, $c^*$ | Aushängungen in Dancing Links (verglichene Wahl, feste Folge), gelesene Listenlängen, Preis einer gelesenen Länge, bei dem beide gleichziehen |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/welches-feld-zuerst-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben:** Items $I = P \cup S$ (primär, sekundär) und Optionen $O_1, \dots, O_m \subseteq I$, jede mit mindestens einem
primären Item. Ein Zustand ist $(C, A)$: die gedeckten Items $C$ und die noch wählbaren Optionen $A$.

| Symbol | Bedeutung |
|---|---|
| $P$ | primäre Items |
| $C, A$ | gedeckte Items und wählbare Optionen eines Zustands |
| $L_i$ | Liste des Items $i$ |
| $R_L, R_E, R_V$ | Mengen der Rollen „leer“, „Einer“, „verzweigen“ (nur primäre Items) |
| $i^*$ | gewähltes Item |
"""
    )
    st.markdown(r"$$L_i = \{o \in A : i \in O_o\}$$")
    st.markdown(r"Alle drei Mengen enthalten nur primäre Items: $R_L, R_E, R_V \subseteq P$. Ein sekundäres Item darf offen "
                r"bleiben; eine leere Liste ist bei ihm keine Sackgasse und eine einzige Option kein Zwang. Unter dieser "
                r"Bedingung verlieren die Prüfungen auf leere und einelementige Listen nie eine Lösung.")
    st.markdown(r"**Die Wahl** in dieser Reihenfolge (bei der Gleichstandsregel „kleinste Nummer“ nimmt jeder Schritt das "
                r"erste zutreffende Item in Nummernfolge):")
    st.markdown(r"$$\exists\, i \in R_L \setminus C : |L_i| = 0 \;\Rightarrow\; i^* = i \quad \text{(Sackgasse)}$$")
    st.markdown(r"$$\text{sonst: } \exists\, i \in R_E \setminus C : |L_i| = 1 \;\Rightarrow\; i^* = i$$")
    st.markdown(r"$$\text{sonst: } i^* = \arg\min_{i \in R_V \setminus C} |L_i| \quad \text{(kleinste Liste) bzw. } i^* = \min (R_V \setminus C) \quad \text{(feste Folge)}$$")
    st.markdown("Treffen mehrere Items zu, entscheidet die Gleichstandsregel; ohne andere Angabe die kleinste Nummer.")
    st.markdown(
        r"""
**Voraussetzung für $R_V$.** Aus $R_V \subseteq C$ soll $P \subseteq C$ folgen, sonst können Lösungen verloren gehen. Geprüft wird
ein hinreichendes Kriterium: $R_V \supseteq P$, oder die primären Items zerfallen in Klassen $K_c$, jede Option nimmt aus
jeder Klasse genau $a_c$ Items, $|K_c| / a_c$ ist für alle Klassen gleich, und $R_V$ enthält eine ganze Klasse $K_c$. Deren
Deckung braucht $|K_c| / a_c$ disjunkte Optionen; diese nehmen aus jeder Klasse $K_d$ zusammen $a_d \cdot |K_c| / a_c = |K_d|$
verschiedene Items und decken sie also ganz.

**Zählen.** Knoten = gesetzte Optionen ohne die Wurzel.

**Zwei unabhängige Teile** (blockweise, Teil 1 zuerst):
"""
    )
    st.markdown(r"$$N = N_1 + S_1 \cdot N_2$$")
    st.markdown(r"**Preis einer gelesenen Länge** ($U$ Aushängungen, $G$ gelesene Längen):")
    st.markdown(r"$$c^* = \frac{U_{\text{fest}} - U}{G}$$")
    st.markdown(
        """
**Literatur.** D. E. Knuth, „Dancing Links“, 2000, [arXiv:cs/0011047](https://arxiv.org/abs/cs/0011047) (Algorithmus X,
Wahl der kleinsten Spalte; die Idee schreibt Knuth dort Golomb und Baumert, 1965, zu, deren Arbeit hier nicht gelesen ist).
Die heutige Fassung mit Items und Optionen, der Wahl der kürzesten Liste, „sharp preference“ und dem Springen zwischen
unabhängigen Teilen wird Knuths TAOCP-Vorabheft zu Dancing Links (2019) zugeschrieben; es ist hier nicht eingesehen.
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Exakte Überdeckung: von der Suche zu den Kosten](https://sebastianhanisch.net/konzepte-exakte-ueberdeckung.html)."
)

sync_query_params({key: st.session_state[key] for key in (
    "e1_stufe", "e1_step", "e2", "e3_raetsel", "e3_zweig", "e3_leer", "e3_eins", "e3_familie", "e4_num", "e4_task", "e4_seed",
    "e5_task", "e5_abbruch", "e6_a", "e6_b", "e6_nummer", "e6_regel")})
