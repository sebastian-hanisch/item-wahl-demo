"""Plotly-Abbildungen und Tabellen der Anzeige. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht
am Diagramm hängen bleiben. Gleichartige Dinge (die vier Suchbäume, Stufen, Varianten) werden gleich gezeichnet.
Matrix und Suchbaum sind wie in der Einstiegsdemo gezeichnet."""

from __future__ import annotations

import math

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import itw_constants as C
from itw_core import BRANCH, DEAD, FORCED, SOLUTION, bits, list_length
from itw_evaluation import STUFEN, fmt_int, fmt_med

KIND_LABELS = {DEAD: "Sackgasse", FORCED: "erzwungen", BRANCH: "Verzweigung", SOLUTION: "Lösung"}
GRUND_LABELS = {"leer": "leere Liste", "einer": "Einer-Zug", "kleinste": "kleinste Liste", "nummer": "kleinste Nummer",
                "zufall": "zufällig", "keine": "kein wählbares Item"}


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height, legend=False):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)",
                      showlegend=legend, legend=dict(orientation="h", y=-0.1))
    return lock_axes(fig)


def option_label(puzzle, o: int) -> str:
    """„O5 {b, d}“."""
    return f"O{o + 1} {{{', '.join(puzzle.problem.items[i] for i in puzzle.problem.options[o])}}}"


def selection_text(options) -> str:
    return "{" + ", ".join(f"O{o + 1}" for o in options) + "}" if options else "{} (nichts gesetzt)"


# ----------------------------------------------------------------------------------------------------------------- Matrix

def build_matrix(puzzle, frame, masks):
    """Die 0/1-Matrix (Zeilen = Optionen, Spalten = Items) im Zustand `frame`: gesetzte, wählbare und gestrichene Optionen;
    in der Kopfzeile die Listenlänge je offenem Item, ein Haken je zugedecktem; orange umrahmt das gewählte Item."""
    problem = puzzle.problem
    chosen = set(frame.chosen)
    active = set(bits(frame.state.active))
    z, text = [], []
    for o, option in enumerate(problem.options):
        value = 3 if o in chosen else 2 if o in active else 1
        z.append([value if i in option else 0 for i in range(problem.n_items)])
        text.append(["1" if i in option else "" for i in range(problem.n_items)])
    headers = []
    for i in range(problem.n_items):
        covered = frame.state.covered >> i & 1
        mark = "✓" if covered else str(list_length(masks, frame.state, i))
        headers.append(f"{problem.items[i]}<br>{mark}")
    labels = [("▶ " if o in chosen else "") + option_label(puzzle, o) for o in range(problem.n_options)]
    colors = [C.COLOR_EMPTY, C.COLOR_REMOVED, C.COLOR_ACTIVE, C.COLOR_CHOSEN]
    scale = []
    for k, color in enumerate(colors):
        scale += [[k / 4, color], [(k + 1) / 4, color]]
    fig = go.Figure(go.Heatmap(z=z, x=list(range(problem.n_items)), y=list(range(problem.n_options)), text=text,
                               texttemplate="%{text}", colorscale=scale, zmin=-0.5, zmax=3.5, showscale=False, xgap=2, ygap=2,
                               hoverinfo="skip"))
    fig.update_xaxes(tickmode="array", tickvals=list(range(problem.n_items)), ticktext=headers, side="top")
    fig.update_yaxes(tickmode="array", tickvals=list(range(problem.n_options)), ticktext=labels, autorange="reversed")
    if frame.item is not None:
        fig.add_shape(type="rect", x0=frame.item - 0.5, x1=frame.item + 0.5, y0=-0.5, y1=problem.n_options - 0.5,
                      line=dict(color=C.COLOR_ITEM, width=3))
    _base(fig, 70 + max(26 * problem.n_options, 150))
    fig.update_layout(margin=dict(l=10, r=10, t=50, b=5))
    return fig


# ------------------------------------------------------------------------------------------------------------------ Baum

def tree_layout(record) -> dict:
    """Koordinaten je Zustand: Blätter der Reihe nach nebeneinander, Eltern in der Mitte ihrer Kinder, Tiefe nach unten."""
    children = {f.number: [] for f in record.frames}
    for f in record.frames:
        if f.parent is not None:
            children[f.parent].append(f.number)
    position = {}
    next_leaf = 0

    def place(number):
        nonlocal next_leaf
        kids = children[number]
        if kids:
            xs = [place(k) for k in kids]
            x = (xs[0] + xs[-1]) / 2
        else:
            x = float(next_leaf)
            next_leaf += 1
        position[number] = (x, record.frames[number - 1].depth)
        return x

    if record.frames:
        place(1)
    return position


def build_tree(record, current: int, width: float, depth: float, legend: bool = True):
    """Der Suchbaum: ein Punkt je Zustand, Farbe = Fall, Beschriftung = die Option, die hierher führt. `width` und `depth`
    legen die Achsen fest, damit die vier Bäume denselben Maßstab haben."""
    positions = tree_layout(record)
    fig = go.Figure()
    xs, ys = [], []
    for f in record.frames:
        if f.parent is not None:
            (px, pd_), (x, d) = positions[f.parent], positions[f.number]
            xs += [px, x, None]
            ys += [pd_, d, None]
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="rgba(128,128,128,0.6)", width=1), hoverinfo="skip",
                             showlegend=False))
    for kind, label in KIND_LABELS.items():
        group = [f for f in record.frames if f.kind == kind]
        if not group:
            continue
        seen = [f.number <= current for f in group]
        fig.add_trace(go.Scatter(
            x=[positions[f.number][0] for f in group], y=[positions[f.number][1] for f in group], mode="markers+text",
            name=label, text=[("Start" if f.via is None else f"O{f.via + 1}") for f in group], textposition="middle right",
            textfont=dict(size=11),
            marker=dict(size=15, color=C.KIND_COLORS[kind], opacity=[1.0 if s else 0.3 for s in seen],
                        line=dict(color="#222", width=[3 if f.number == current else 0 for f in group])),
            hovertext=[f"Zustand {f.number}: {label}, gesetzt {selection_text(f.chosen)}" for f in group], hoverinfo="text"))
    fig.update_xaxes(visible=False, range=[-0.5, max(width, 1.0) + 0.9])
    fig.update_yaxes(visible=False, range=[max(depth, 1) + 0.5, -0.5])
    _base(fig, 100 + 60 * int(max(depth, 1)), legend=legend)
    return fig


def tree_extent(records) -> tuple[float, int]:
    """Gemeinsame Breite und Tiefe über mehrere Aufzeichnungen."""
    layouts = [tree_layout(r) for r in records]
    return max(x for p in layouts for x, _ in p.values()), max(d for p in layouts for _, d in p.values())


# --------------------------------------------------------------------------------------------------------- Balken (Zehnerlog)

def _log_bars(labels, values, texts, colors, title, height=None):
    """Waagrechte Balken in Zehnerpotenzen; Werte 0 bekommen die Länge 0 und ihren Text."""
    lengths = [math.log10(v) + 0.15 if v and v > 0 else 0.0 for v in values]
    fig = go.Figure(go.Bar(y=labels, x=lengths, orientation="h", text=texts, textposition="outside", cliponaxis=False,
                           marker=dict(color=colors, line=dict(color="rgba(80,80,80,0.5)", width=1)),
                           hovertext=texts, hoverinfo="y+text"))
    top = max(lengths + [1.0])
    step = max(1, int(top // 6) + 1)
    ticks = list(range(0, int(top) + 1, step))
    fig.update_xaxes(title_text=title, range=[0, top * 1.55], tickmode="array", tickvals=[t + 0.15 for t in ticks],
                     ticktext=[fmt_int(10 ** t) for t in ticks])
    fig.update_yaxes(autorange="reversed")
    return _base(fig, height or 60 + 34 * len(labels))


def build_leiter(leiter: dict, feld: str = "knoten", aktiv: str | None = None):
    """Die vier Stufen als Balken (feld: "knoten" oder "gelesen"); abgebrochene Läufe mit „>“."""
    stufen = [s for s in STUFEN if s in leiter]
    werte = [leiter[s][feld] for s in stufen]
    texte = [("> " if leiter[s].get("abbruch") else "") + fmt_int(w) for s, w in zip(stufen, werte)]
    farben = [C.STUFEN_FARBEN[s] for s in stufen]
    titel = {"knoten": "Knoten (logarithmische Achse)", "gelesen": "gelesene Listenlängen (logarithmische Achse)"}[feld]
    return _log_bars([C.STUFEN_LABELS[s] for s in stufen], werte, texte, farben, titel)


def build_sudoku_leiter(mediane: dict, feld: str = "median"):
    werte = [mediane[s][feld] for s in STUFEN]
    texte = [fmt_med(w) + (f" ({mediane[s]['abbrueche']} Abbrüche)" if feld == "median" and mediane[s]["abbrueche"] else "")
             for s, w in zip(STUFEN, werte)]
    titel = "Knoten im Median (logarithmische Achse)" if feld == "median" else "gelesene Längen im Median (logarithmisch)"
    return _log_bars([C.STUFEN_LABELS[s] for s in STUFEN], werte, texte, [C.STUFEN_FARBEN[s] for s in STUFEN], titel)


def build_rollen(werte: dict, labels: dict, gewaehlt: str):
    """Balken je Rollenbelegung (Schlüssel wie „EAA“); die gewählte ist hervorgehoben."""
    keys = list(werte)
    farben = [C.COLOR_ITEM if k == gewaehlt else C.COLOR_CHOSEN if k == "AAA" else C.COLOR_ACTIVE for k in keys]
    return _log_bars([labels[k] for k in keys], [werte[k] for k in keys], [fmt_med(werte[k]) for k in keys], farben,
                     "Knoten (logarithmische Achse)")


def build_fokus(laeufe: dict, labels: dict, gewaehlt: str):
    keys = list(labels)
    farben = [C.COLOR_ITEM if k == gewaehlt else C.COLOR_ACTIVE for k in keys]
    werte = [laeufe[k]["knoten"] for k in keys]
    texte = [("> " if laeufe[k]["abbruch"] else "") + fmt_int(laeufe[k]["knoten"]) for k in keys]
    return _log_bars([labels[k] for k in keys], werte, texte, farben, "Knoten (logarithmische Achse)")


# ------------------------------------------------------------------------------------------------------------- Verteilung

def build_streuung(zeilen):
    """`zeilen`: (Beschriftung, Liste von Werten über Zufalls-Seeds, [(Name, Wert, Farbe)] als Marken). Ein Punkt je Seed."""
    fig = make_subplots(rows=len(zeilen), cols=1, shared_xaxes=False, vertical_spacing=0.28 if len(zeilen) > 1 else 0.1,
                        subplot_titles=[z[0] for z in zeilen])
    for row, (_, werte, marken) in enumerate(zeilen, start=1):
        if werte:
            hoehen = [((k % 5) - 2) * 0.08 for k in range(len(werte))]
            fig.add_trace(go.Scatter(x=werte, y=hoehen, mode="markers", marker=dict(size=9, color=C.COLOR_ACTIVE, opacity=0.8),
                                     hovertext=[f"Zufalls-Seed {k + 1}: {fmt_int(w)}" for k, w in enumerate(werte)],
                                     hoverinfo="text", showlegend=False), row=row, col=1)
        for name, wert, farbe in marken:
            fig.add_trace(go.Scatter(x=[wert, wert], y=[-0.45, 0.45], mode="lines", line=dict(color=farbe, width=3),
                                     name=name, hovertext=f"{name}: {fmt_int(wert)}", hoverinfo="text",
                                     showlegend=row == 1), row=row, col=1)
        fig.update_yaxes(visible=False, range=[-0.6, 0.6], row=row, col=1)
    _base(fig, 150 + 110 * len(zeilen), legend=True)
    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.2))
    return fig


# ----------------------------------------------------------------------------------------------------------------- Kosten

def build_kosten(werte: dict, gewaehlt: str):
    """Drei Panele (Knoten, Aushängungen, gelesene Längen), je Variante ein Balken; die gewählte ist umrandet."""
    namen = list(C.VARIANTEN_LABELS)
    fig = make_subplots(rows=1, cols=3, subplot_titles=("Knoten", "Aushängungen", "gelesene Längen"), horizontal_spacing=0.08)
    for col, feld in enumerate(("knoten", "updates", "gelesen"), start=1):
        y = [werte[v][feld] for v in namen]
        fig.add_trace(go.Bar(x=[C.VARIANTEN_LABELS[v].replace("kleinste, ", "kl. ") for v in namen], y=y,
                             marker=dict(color=[C.VARIANTEN_FARBEN[v] for v in namen],
                                         line=dict(color="#222", width=[3 if v == gewaehlt else 0 for v in namen])),
                             text=[fmt_int(w) for w in y], textposition="outside", cliponaxis=False, showlegend=False,
                             hovertemplate="%{x}: %{y}<extra></extra>"), row=1, col=col)
        fig.update_yaxes(range=[0, max(y + [1]) * 1.2], showticklabels=False, row=1, col=col)
    _base(fig, 340)
    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10))
    fig.update_xaxes(tickangle=-40)
    return fig


# --------------------------------------------------------------------------------------------------------------- Tabellen

def leiter_tabelle(leiter: dict) -> pd.DataFrame:
    rows = []
    for s in STUFEN:
        if s not in leiter:
            continue
        e = leiter[s]
        loesungen = fmt_int(e["loesungen"])
        if e["abbruch"]:
            loesungen = f"mindestens {loesungen} (abgebrochen)"
        rows.append({"Stufe": C.STUFEN_LABELS[s], "Knoten": ("mehr als " if e["abbruch"] else "") + fmt_int(e["knoten"]),
                     "gelesene Längen": "nicht gemessen" if e["gelesen"] is None else fmt_int(e["gelesen"]),
                     "Lösungen": loesungen})
    return pd.DataFrame(rows)


def kosten_tabelle(werte: dict, c_werte: dict) -> pd.DataFrame:
    rows = []
    for v, label in C.VARIANTEN_LABELS.items():
        w = werte[v]
        c = c_werte.get(v)
        rows.append({"Variante": label, "Knoten": fmt_int(w["knoten"]), "Aushängungen": fmt_int(w["updates"]),
                     "gelesene Längen": fmt_int(w["gelesen"]),
                     "c*": "—" if c is None else f"{c:.2f}".replace(".", ",")})
    return pd.DataFrame(rows)
