"""Konstanten: Aufgaben der Experimente, Regler-Grenzen, Texte der Auswahlfelder, Farben und Presets."""

from pathlib import Path

MESSUNGEN_PATH = Path(__file__).resolve().parent / "itw_messungen.json"

TASK_LABELS = {
    "q4": "4 Damen", "q5": "5 Damen", "q6": "6 Damen", "q7": "7 Damen", "q8": "8 Damen", "q9": "9 Damen", "q10": "10 Damen",
    "q11": "11 Damen", "q12": "12 Damen (vorgerechnet)",
    "p320": "Pentomino 3×20", "p320g": "Pentomino 3×20, Optionen gestrichen",
    "p415": "Pentomino 4×15 (vorgerechnet)", "p512": "Pentomino 5×12 (vorgerechnet)",
    "p610": "Pentomino 6×10, nur die zwei Enden (vorgerechnet)",
    "sudoku": "Sudoku, Median über 40 Rätsel (vorgerechnet)",
}

# Experiment 1: die Leiter an der Handmatrix
STUFEN_LABELS = {"fest": "feste Folge", "fest+leer": "+ leere Liste", "fest+leer+einer": "+ Einer-Züge",
                 "kleinste": "kleinste Liste"}
E1_STEP_MAX = 7    # Zustände der längsten Stufe (feste Folge: 6 Knoten + 1)

# Experiment 2: die Leiter. Live bis 11 Damen und 3×20; alles andere vorgerechnet.
E2_TASKS = ("q4", "q5", "q6", "q7", "q8", "q9", "q10", "q11", "q12", "p320", "p415", "p512", "p610", "sudoku")
E2_FROZEN = ("q12", "p415", "p512", "p610", "sudoku")

# Experiment 3: aus welcher Menge?
E3_FAMILIEN = ("q8", "q10", "q11", "p320", "p320g")
MENGEN = {"eng": "eng", "alle": "alle Items"}
SUDOKU_SEED_MIN, SUDOKU_SEED_MAX = 1, 40
E3_ENG_NAME = {"q": "Reihen", "p": "Felder"}

# Experiment 4: Reihenfolge, Gleichstand, Zufall
NUMMERIERUNGEN = {"kurz": "kurze Seite zuerst (Felder spaltenweise)", "lang": "lange Seite zuerst (Felder zeilenweise)"}
E4_TASKS = ("q8", "q10", "p320")
SEED_MIN, SEED_MAX, DEFAULT_SEED = 1, 999999, 1

# Experiment 5: was kostet das Hinsehen?
E5_TASKS = ("q8", "q10", "p320", "sudoku")
E5_LABELS = {"q8": "8 Damen", "q10": "10 Damen", "p320": "Pentomino 3×20 (vorgerechnet)",
             "sudoku": "40 Sudokus zusammen (vorgerechnet)"}
E5_FROZEN = ("p320", "sudoku")
ABBRUCH = {"nie": "nie (ganze Liste ansehen)", "null": "bei der ersten leeren Liste", "eins": "bei der ersten Liste mit höchstens 1"}
ABBRUCH_VARIANTE = {"nie": "kleinste", "null": "ab0", "eins": "ab1"}
VARIANTEN_LABELS = {"fest": "feste Folge", "kleinste": "kleinste, ganze Liste", "ab0": "kleinste, Abbruch bei 0",
                    "ab1": "kleinste, Abbruch bei höchstens 1"}

# Experiment 6: zwei Aufgaben in einer. Jedes Paar rechnet alle sechs Läufe live (größte Läufe knapp 500 000 Knoten).
TEILE = {
    "ring": "Ring (4 Items, 2 Lösungen)", "dreieck": "Dreieck (3 Items, keine Lösung)",
    "dom22": "Domino 2×2", "dom24": "Domino 2×4", "dom26": "Domino 2×6", "dom28": "Domino 2×8", "dom210": "Domino 2×10",
    "dom44": "Domino 4×4", "dom45": "Domino 4×5",
    "q4": "4 Damen", "q6": "6 Damen", "q8": "8 Damen",
    "m4": "verstümmeltes 4×4-Brett (keine Lösung)", "m6": "verstümmeltes 6×6-Brett (keine Lösung)",
}
FOKUS_REGELN = {"kleinste": "kleinste Liste", "blockweise": "blockweise (erst ein Teil ganz)", "fest": "feste Folge"}
FOKUS_ZUERST = {"A": "A zuerst", "B": "B zuerst"}
FOKUS_BUDGET = 5_000_000

# Farben
COLOR_CHOSEN = "#2F6B65"
COLOR_ACTIVE = "#4c78a8"
COLOR_REMOVED = "#c9c9c9"
COLOR_EMPTY = "rgba(150,150,150,0.10)"
COLOR_ITEM = "#e4572e"
COLOR_SOLUTION = "#59a14f"
COLOR_DEAD = "#e15759"
COLOR_FORCED = "#f2b134"
COLOR_BRANCH = "#4c78a8"
KIND_COLORS = {"dead": COLOR_DEAD, "forced": COLOR_FORCED, "branch": COLOR_BRANCH, "solution": COLOR_SOLUTION}
STUFEN_FARBEN = {"fest": "#bab0ac", "fest+leer": "#76b7b2", "fest+leer+einer": "#4c78a8", "kleinste": "#2F6B65"}
VARIANTEN_FARBEN = {"fest": "#bab0ac", "kleinste": "#2F6B65", "ab0": "#4c78a8", "ab1": "#b07aa1"}

# Presets („Schnellstart“): jedes setzt alle Regler aller Experimente.
_BASIS = {
    "e1_stufe": "fest", "e1_step": 1,
    "e2": "q8",
    "e3_raetsel": 1, "e3_zweig": "eng", "e3_leer": "alle", "e3_eins": "alle", "e3_familie": "p320g",
    "e4_num": "kurz", "e4_task": "q8", "e4_seed": DEFAULT_SEED,
    "e5_task": "q8", "e5_abbruch": "nie",
    "e6_a": "ring", "e6_b": "dreieck", "e6_nummer": "A", "e6_regel": "kleinste",
}
PRESETS = {
    "Handmatrix": dict(_BASIS),
    "8 Damen": {**_BASIS, "e1_stufe": "kleinste", "e3_familie": "q8", "e6_a": "q8", "e6_b": "dom26"},
    "Sudoku mit Verzweigung": {**_BASIS, "e2": "sudoku", "e3_raetsel": 2, "e3_zweig": "eng", "e3_leer": "eng",
                               "e3_eins": "eng", "e5_task": "sudoku"},
    "Pentomino 3×20": {**_BASIS, "e2": "p320", "e3_familie": "p320g", "e4_task": "p320", "e5_task": "p320"},
    "Zwei Aufgaben in einer": {**_BASIS, "e6_a": "dom210", "e6_b": "m6", "e6_nummer": "A", "e6_regel": "kleinste"},
}
PRESET_HELP = {
    "Handmatrix": "Sechs Items, acht Optionen: die vier Stufen der Wahl zum Nachrechnen von Hand.",
    "8 Damen": "Die vier Stufen und die Verzweigungsmenge an 8 Damen; dazu 8 Damen und Domino 2×6 in einer Matrix.",
    "Sudoku mit Verzweigung": "Rätsel 2: nur die Zellen prüfen und nur nach ihnen verzweigen, verglichen mit allen Items.",
    "Pentomino 3×20": "Die zwölf Pentominos: Leiter, Menge zum Verzweigen (Optionen gestrichen), Nummerierung und Kosten.",
    "Zwei Aufgaben in einer": "Domino 2×10 und ein unlösbares Brett in einer Matrix: Wer zuerst nummeriert ist, entscheidet.",
}
