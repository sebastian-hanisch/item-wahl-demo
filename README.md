# Welches Item zuerst? – Streamlit-Demo

<!-- TODO nach dem Deploy: direkt hierher den Live-Link setzen (Leerzeile davor und danach):
**[→ Demo live ausprobieren](https://sebastianhanisch-item-wahl-demo.streamlit.app/)** -->

Konzept-Demo der Reihe „Exakte Überdeckung und Dancing Links“ für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Sie setzt auf der Einstiegsdemo [algorithmus-x-demo](https://github.com/sebastian-hanisch/algorithmus-x-demo) auf und ändert an der Suche nur eine Zeile: **welches offene Item als Nächstes drankommt**. Dort ist die Wahl festgelegt (kleinste Liste, alle primären Items, bei Gleichstand die kleinste Nummer); hier ist sie der Gegenstand. Die Matrix bleibt gleich; was in ihr steht, ist die Frage von [ueberdeckung-modellieren-demo](https://github.com/sebastian-hanisch/ueberdeckung-modellieren-demo).

## Warum dieses Problem

Die Wahl des nächsten Items kann die Größe des Suchbaums ändern. Läuft die Suche zu Ende, sind die Lösungen dieselben, solange die Wahl unter einer zulässigen Menge verzweigt. Meist wird dafür eine Regel genannt, die **kleinste Liste** (oft MRV, „minimum remaining values“). In ihr stecken mehrere Dinge: leere Listen früh sehen, erzwungene Züge sofort nehmen und unter den übrigen das Item mit den wenigsten Optionen wählen, dazu die Frage, unter welchen Items man wählen darf.

**Kernfrage:** Welches Item kommt als Nächstes, und was davon spart Knoten?

**Kurz gesagt:** Welcher Teil der Regel wirkt, hängt an der Aufgabe. Beim Sudoku (40 eigene minimale Rätsel) liegen mit den Zellen zuerst nummeriert die Prüfung auf leere Listen und die Einer-Züge bei **fester** Folge im Median bei 74,5 Knoten, die volle Regel bei 68,5; mit den Ziffern-Items zuerst und den Zellen zuletzt sind es 79,5 und 75,5. Beim Pentomino 3×20 und 5×12 (Felder mit der kurzen Seite zuerst nummeriert, V in einer Lage) teilen diese Prüfungen die Knotenzahl nur durch 1,06 und 1,56, erst die Wahl der kürzesten Liste obendrauf durch 1,69 und 2,79. Auf neun Aufgaben (Damen n = 8 bis 12 und die Pentomino-Rechtecke 3×20, 4×15, 5×12 und 6×10, alle Lösungen, Knoten ohne Wurzel, Felder mit der kurzen Seite zuerst nummeriert) braucht die feste Folge das 1,72- bis 7,32-Fache der Knoten der kleinsten Liste. Die Einstiegsdemo nennt für ihre eigenen 18 Aufgaben (kleine Bretter, Dominos, Damen bis 10 und das 3×20, dort als Auswahlen samt der leeren gezählt) das 1,00- bis 2,16-Fache: eine andere Aufgabenmenge, die bei den Damen und den Pentominos früher endet. Ob man nur nach den Zellen oder nach allen Items **verzweigt** (Prüfungen jeweils über alle Items), gibt bei den 40 Sudokus mit den Zellen zuerst nummeriert in 40 von 40 Rätseln dieselbe Knotenzahl, mit den Ziffern-Items zuerst und den Zellen zuletzt aber nur in 17 von 40 (nur nach den Zellen: in 15 Rätseln weniger, in 8 mehr Knoten; Mediane 69 gegen 75,5; gemessen, kein Satz). Der große Abstand bleibt in beiden Nummerierungen: Verzweigt wird nur nach den Zellen, und sehen auch die Prüfungen die Ziffern-Items nicht, braucht ein Rätsel im Median das 5,06-Fache (Zellen zuerst) bzw. das 5,10-Fache (Ziffern zuerst) der Knoten, die es mit Prüfungen über alle Items braucht. Beim 3×20 mit gestrichenen Optionen entscheidet die Verzweigungsmenge (12 542 gegen 1 258 Knoten). Das gilt für diese Familien, diese Nummerierungen und die Zähleinheit Knoten; es ist kein allgemeiner Satz über die kleinste Liste.

## Modell

* **Items** und **Optionen** (so nennt es Knuth; OR-Texte führen Items als Zeilen und Optionen als Spalten einer 0/1-Matrix). **Primäre** Items genau einmal, **sekundäre** höchstens einmal.
* Die Wahl hat drei **Rollen**, jede mit eigener Menge primärer Items: **leer** (vorher auf eine leere Liste prüfen), **Einer** (eine Liste mit genau einer Option sofort nehmen), **verzweigen** (sonst unter diesen Items wählen). Bei mehreren Treffern entscheidet die Gleichstandsregel, ohne andere Angabe die kleinste Nummer.
* **Leiter** (jede Stufe über alle primären Items, in dieser Reihenfolge zugeschaltet): feste Folge (kleinste offene Nummer) → + leere Liste → + Einer-Züge → kleinste Liste. Welchen Anteil eine Stufe bekommt, hängt an dieser Reihenfolge.
* **Zähleinheit Knoten** = gesetzte Optionen ohne die Wurzel; Optionen in Nummernfolge. **Gelesen** = Zahl der Listenlängen, die die Wahl ansieht; die feste Folge ohne Prüfungen sieht keine an (die eine Länge, an der die Suche danach den Abbruch prüft, zählt nicht).
* **Voraussetzung für eine eingeschränkte Verzweigungsmenge:** Sind alle ihre Items gedeckt, müssen alle primären gedeckt sein (beim Sudoku: 81 belegte Zellen heißen jede Ziffer je Zeile, Spalte und Block genau einmal). Ohne diese Voraussetzung können Lösungen verloren gehen. Die Prüfungen auf leere und einelementige Listen verlieren dagegen nie eine Lösung, solange sie nur primäre Items ansehen (ein sekundäres Item darf offen bleiben: eine leere Liste ist bei ihm keine Sackgasse, eine einzige Option kein Zwang). Die App prüft ein hinreichendes Kriterium (eine ganze Klasse von Items, die jede Option gleich oft trifft) und bietet nur zulässige Mengen an; nur nach den ersten drei Reihen von 6 Damen zu verzweigen (Prüfungen über alle Items), findet 2 statt 4 Lösungen.
* **Nummerierung:** Pentomino: Felder spaltenweise (kurze Seite zuerst) oder zeilenweise (lange Seite zuerst), danach die zwölf Teile alphabetisch; V nur in der ersten seiner vier Lagen. n Damen: erst die Reihen, dann die Spalten, Diagonalen sekundär. Sudoku: erst die Zellen, dann Ziffer je Zeile, Spalte, Block („Zellen zuerst“; alle Sudoku-Zahlen gelten damit, wo nichts anderes steht). Zum Vergleich „Ziffern zuerst“ (`itw_sudoku.ziffern_zuerst`): dieselben Rätsel und Optionen, die Ziffern-Items in alter Folge vorn, die Zellen in alter Folge zuletzt. Die Handmatrix dieser Demo (a bis f, acht Optionen {a b d}, {a c e}, {a d}, {b c}, {b d}, {b d f}, {c d}, {d e f}) ist eine andere als die der Einstiegsdemo.

Die Formeln stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

| Verfahren | Was es tut |
|---|---|
| Algorithmus X mit zerlegter Wahl | eigene Rekursion (`itw_suche.py`) aus den Einheiten des kopierten Kerns und der Wahl (`itw_wahl.py`: Längen ansehen, leere Liste, Einer, Verzweigungsregel); der kopierte Kern `itw_core.solve` kennt keine getrennten Mengen für die Prüfungen |
| feste Folge, + leere Liste, + Einer-Züge, kleinste Liste | die vier Stufen der Leiter |
| zufälliges Item | ein beliebiges offenes Item (SplitMix64), ohne Prüfungen oder mit Leer- und Einer-Prüfung (Einer: kleinste Nummer) |
| Dancing Links mit Zählern | Aushängungen („Updates“) und gelesene Längen; Varianten: feste Folge, ganze Kopfzeile lesen, Abbruch bei Länge 0, Abbruch bei Länge höchstens 1 |
| blockweise | zwei unabhängige Teile in einer Matrix: kleinste Liste, aber erst ein Teil ganz; dafür gilt N(erst) + S(erst) · N(zweit) |
| eigener Sudoku-Erzeuger | zufälliges volles Gitter, dann Vorgaben streichen, solange die Lösung eindeutig bleibt (Zufalls-Seeds 1 bis 40, 22 bis 27 Vorgaben, Median 24); die Eindeutigkeitsprüfung nutzt selbst die kürzeste Liste |

**Vorgerechnet** (`itw_messungen.json`, Erzeuger `tools/itw_make_messungen.py` mit `--check`) und in der App so gekennzeichnet: die Leiter für 12 Damen, 4×15, 5×12, die beiden Enden beim 6×10 und die Sudoku-Mediane und -Leitern (auch mit den Ziffern-Items zuerst), alle Verteilungen über Zufalls-Seeds, die Läufe mit Budget 20 000 000, die Kosten am 3×20 und an den 40 Sudokus und die 5 500 Zufallssummen. Alle Werte sind Zählungen oder Mediane und Verhältnisse von Zählungen, ohne Zeiten.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen: Knoten ohne Wurzel. Die Tests zu jeder Zeile stehen in `tests/test_claims.py`.

### Die Leiter (alle Lösungen)

| Aufgabe | feste Folge | + leere Liste | + Einer-Züge | kleinste Liste | Prüfungen teilen durch | letzte Stufe teilt durch |
|---|---|---|---|---|---|---|
| 8 Damen | 2 056 | 1 584 | 1 338 | 1 198 | 1,54 | 1,12 |
| 10 Damen | 35 538 | 25 328 | 19 488 | 16 447 | 1,82 | 1,18 |
| 12 Damen | 856 188 | 571 178 | 425 895 | 327 812 | 2,01 | 1,30 |
| Pentomino 3×20 | 39 046 | 37 304 | 36 928 | 21 802 | 1,06 | 1,69 |
| Pentomino 4×15 | 834 419 | 708 910 | 673 437 | 380 445 | 1,24 | 1,77 |
| Pentomino 5×12 | 3 791 680 | 2 690 518 | 2 428 792 | 871 975 | 1,56 | 2,79 |
| Sudoku, Zellen zuerst, Median über 40 | 97 744 (Untergrenze) | 7 128,5 | 74,5 | 68,5 | – | 1,09 (Mediane) |
| Sudoku, Ziffern zuerst, Median über 40 | 94 865 | 7 637,5 | 79,5 | 75,5 | – | 1,05 (Mediane) |

* Beim Sudoku bricht die feste Folge ohne Prüfungen mit den Zellen zuerst in 20 von 40 Rätseln am Budget von 100 000 Knoten ab; deshalb ist ihr Median dort nur eine Untergrenze. Mit den Ziffern-Items zuerst sind es 19 Abbrüche, weniger als die Hälfte: Der Median ist dann bestimmt.
* Auch die Zahl der festen Folge mit beiden Prüfungen hängt an der Nummerierung (Median 74,5 mit den Zellen zuerst, 79,5 mit den Ziffern-Items zuerst; je Rätsel gleich viele Knoten in beiden nur in 14 von 40).
* Ohne jede Verzweigung (Knoten = offene Zellen) lösen „+ Einer-Züge“ und „kleinste Liste“ in beiden Nummerierungen je 12 von 40 Rätseln.
* Alle Pentomino-Zeilen gelten für Felder, die mit der kurzen Seite zuerst nummeriert sind, und V in nur einer Lage. Dass dort bei 3×20, 4×15 und 5×12 die letzte Stufe durch mehr teilt als die Prüfungen, ist für diese Nummerierung gezählt, nicht für andere.
* Beim 6×10 sind nur die beiden Enden gemessen: 11 892 061 gegen 1 625 066 Knoten (7,32).

### Aus welcher Menge? (kleinste Liste; E = enge Menge, A = alle primären Items; Reihenfolge verzweigen / leer / Einer)

Enge Menge: beim Sudoku die Zellen, bei den Damen die Reihen, beim Pentomino die Felder.

| Aufgabe | EEE | EAE | EEA | EAA | AAA |
|---|---|---|---|---|---|
| Sudoku, Zellen zuerst, Median über 40 | 381,5 | 244,5 | 71,5 | 68,5 | 68,5 |
| Sudoku, Ziffern zuerst, Median über 40 | 381,5 | 244,5 | 79 | 69 | 75,5 |
| 8 Damen | 1 360 | 1 234 | – | 1 200 | 1 198 |
| 12 Damen | 416 828 | 368 544 | – | 340 547 | 327 812 |
| 3×20, 1 182 Optionen | 27 292 | 27 252 | 27 272 | 27 202 | 21 802 |
| 3×20, 716 Optionen (gestrichen) | 19 527 | 18 173 | 13 055 | 12 542 | **1 258** |
| 4×15, 1 618 Optionen | 458 066 | 451 733 | 454 874 | 448 733 | 380 445 |
| 4×15, 1 375 Optionen (gestrichen) | 448 077 | 441 295 | 443 042 | 436 832 | 258 701 |

* **Sudoku, Verzweigen:** Mit den Zellen zuerst nummeriert haben EAA und AAA in allen 40 Rätseln dieselbe Knotenzahl, mit den Ziffern-Items zuerst nur in 17 von 40 (EAA in 15 Rätseln weniger, in 8 mehr Knoten; Mediane 69 gegen 75,5; EAA durch AAA je Rätsel im Median 1,00, Spanne 0,40 bis 1,37). Beides ist gemessen, kein Satz; auch bei den lateinischen Quadraten unten unterscheiden sich EAA und AAA.
* **Sudoku, Prüfen:** Werden die Ziffern-Items in keiner Rolle angesehen (EEE; in beiden Nummerierungen je Rätsel dieselbe Knotenzahl, weil die Zellen untereinander ihre Folge behalten), sind es gegen EAA, also bei gleicher Verzweigungsmenge, je Rätsel im Median das 5,06-Fache mit den Zellen zuerst und das 5,10-Fache mit den Ziffern-Items zuerst (größtes Verhältnis jeweils 20,6; in keinem Rätsel weniger). Gegen AAA sind es das 5,06-Fache (größtes 20,6) bzw. das 4,37-Fache (größtes 23,9), ebenfalls in keinem Rätsel weniger. Die Einer-Rolle wirkt in beiden Nummerierungen im Median stärker (EEE 381,5 → EEA 71,5 bzw. 79) als die Leer-Rolle (→ EAE 244,5). Mit der Einer-Rolle allein (EEA) sind es mit den Zellen zuerst in 21 von 40 Rätseln gleich viele Knoten wie mit allen und nirgends weniger, mit den Ziffern-Items zuerst nur in 13 von 40 (in 10 weniger, in 17 mehr).
* **Gestrichen** heißt: Optionen, die ein freies Gebiet hinterlassen, das nicht in Fünfer aufgeht, fehlen. Sie kommen in keiner Lösung vor. Dürfen dann beim 3×20 auch die Teile zum Verzweigen gewählt werden, sinkt die Knotenzahl von 12 542 auf 1 258 (9,97-fach); mit der vollen Optionsmenge nur von 27 202 auf 21 802.
* **Verzweigung und beide Prüfungen nur über die zwölf Teile:** Dürfen alle drei Rollen nur die Teile ansehen, brechen mit der vollen Optionsmenge 3×20 und 4×15 nach 20 000 000 Knoten ab (bis dahin 0 bzw. 14 Lösungen). Mit gestrichenen Optionen endet dieselbe Wahl beim 3×20 nach 11 617 Knoten. Über den Fall, dass nur die Verzweigung auf die Teile beschränkt ist und die Prüfungen alle Items sehen, sagen diese Zahlen nichts; er ist hier nicht gemessen.
* **Lateinische Quadrate** (60 % leer, nur bis zur ersten Lösung, je 20, Budget 2 000 000): n = 10: EEE Median 96,5 (größter 2 724), EAA 60 (68), AAA 60 (64). n = 14: EEE Median 242,5 mit **5 von 20 abgebrochen**; EAA 117 (167), AAA 117 (147). Mit den Zellen zuerst nummeriert sind hier die Mediane von EAA und AAA gleich, die größten Werte nicht (eine andere Nummerierung ist hier nicht gemessen).

### Reihenfolge, Gleichstand, Zufall

| 3×20, V in einer Lage | kurze Seite zuerst | lange Seite zuerst |
|---|---|---|
| feste Folge | 39 046 | mehr als 20 000 000 (keine Lösung bis dahin) |
| kleinste Liste | 21 802 | 21 804 |

* Vergleich nach außen: Mit allen vier Lagen von V braucht die feste Folge mit kurzer Seite zuerst 71 190 Knoten, mit Wurzel gezählt 71 191; diese Zahl wird Knuth für die Anordnung 20×3 zugeschrieben (TAOCP, Vorabheft zu Dancing Links, 2019; nicht eingesehen, die Übereinstimmung ist also nicht geprüft).
* **Zufälliges offenes Item** (je 20 Zufalls-Seeds für die Damen, 5 für das 3×20): 8 Damen ohne Prüfung Median 2 845 (2 629 bis 3 073), mit Leer- und Einer-Prüfung 1 268,5 (1 194 bis 1 468), kleinste Liste 1 198. 10 Damen: 59 264,5 (55 437 bis 65 217) bzw. 19 200 (17 417 bis 21 443) gegen 16 447. Beim 3×20 brechen alle 5 Seeds, mit und ohne Prüfung, nach 1 000 000 Knoten ab (kleinste Liste: 21 802).

| Kleinste Liste, Gleichstand | kleinste Nummer | größte Nummer | zufällig: Spanne (Zufalls-Seeds) |
|---|---|---|---|
| 8 Damen | 1 198 | 1 198 | 947 bis 1 095 (10) |
| 10 Damen | 16 447 | 16 447 | 11 717 bis 15 107 (10) |
| 12 Damen | 327 812 | 327 812 | 227 330 bis 267 993 (3) |
| 3×20 | 21 802 | 23 067 | 21 941 bis 23 830 (10) |
| 4×15 | 380 445 | 431 095 | 383 560 bis 427 425 (3) |

* Bei 8, 10 und 12 Damen liegt **jeder der 23 vorgerechneten zufälligen Gleichstände unter** der Nummernregel. Beim 3×20 (10 Zufalls-Seeds) und 4×15 (3) lag keiner der vorgerechneten darunter; mit mehr Zufalls-Seeds kommt das vor: beim 3×20 liegen von den Zufalls-Seeds 11 bis 60 zwölf darunter (kleinster Wert 20 791 beim Zufalls-Seed 40), und auch beim 4×15 kam es in einer größeren Probe vor.
* Bei den Damen geben kleinste und größte Nummer zwingend gleich viele Knoten: Spiegelt man das Brett an der Nebendiagonalen, wird aus Item i (Reihen, dann Spalten, ab 0) das Item 2n − 1 − i, und die Optionen gehen in Optionen über (`test_eigenschaften_item_wahl.py`).
* Sudoku, je Rätsel, ausgehend von „Zellen zuerst“: Knoten mit größter durch kleinste Nummer im Median 1,00, Spanne 0,47 bis 3,23.

### Was die Wahl kostet (Dancing Links)

**c\*** = (Aushängungen der festen Folge − Aushängungen hier) / gelesen: So viele Aushängungen dürfte eine gelesene Länge kosten, bis die feste Folge bei „Aushängungen + c · gelesen“ gleichzieht. Aushängungen und gelesene Längen werden nicht addiert; was eine Länge an Speicherzugriffen kostet, ist **nicht gemessen**.

| Aufgabe | Variante | Knoten | Aushängungen | gelesen | c\* |
|---|---|---|---|---|---|
| 8 Damen | feste Folge | 2 056 | 30 577 | 0 | – |
| 8 Damen | kleinste, ganze Liste | 1 198 | 21 121 | 7 104 | 1,33 |
| 8 Damen | Abbruch bei 0 | 1 198 | 21 121 | 6 527 | 1,45 |
| 8 Damen | Abbruch bei höchstens 1 | 1 372 | 22 879 | 3 984 | 1,93 |
| 10 Damen | feste Folge | 35 538 | 540 439 | 0 | – |
| 10 Damen | ganze Liste / ab 0 / ab 1 | 16 447 / 16 447 / 19 602 | 308 947 / 308 947 / 341 013 | 115 630 / 104 789 / 65 403 | 2,00 / 2,21 / 3,05 |
| 3×20 | feste Folge | 39 046 | 13 906 771 | 0 | – |
| 3×20 | ganze Liste / ab 0 / ab 1 | 21 802 / 21 802 / 22 791 | 7 682 880 / 7 682 880 / 7 825 474 | 687 306 / 391 956 / 353 502 | 9,06 / 15,88 / 17,20 |

* Der Abbruch bei 0 ändert den Baum nie. Der Abbruch bei höchstens 1 nimmt die **erste** solche Liste, auch wenn weiter hinten eine leere steht, und braucht auf diesen Aufgaben mehr Knoten.
* **Sudoku** (Summen über die 40 Rätsel, Zellen zuerst): Mit der ganzen Liste werden je Aushängung 7,33 Längen gelesen. Mit Abbruch bei höchstens 1 braucht ein Rätsel im Median das 1,047-Fache der Knoten und liest das 0,24-Fache. Die feste Folge ist hier kein Gegner (20 von 40 über dem Budget), ein c\* gibt es dafür nicht.

### Zwei Aufgaben in einer Matrix: die Falle

| Teil A + Teil B | kleinste, A / B zuerst nummeriert | blockweise A→B / B→A | feste Folge, A / B zuerst | getrennt gelöst |
|---|---|---|---|---|
| Domino 2×10 + verstümmeltes 6×6 (unlösbar) | **84 335** / 944 | 84 335 / 944 | 476 380 / 5 349 | 1 263 |
| 8 Damen + Domino 2×6 | 15 618 / 15 618 | 5 246 / 15 618 | **6 104** / 26 772 | 1 242 |
| Domino 4×5 + 6 Damen | 10 809 / 10 809 | 10 809 / 1 546 | 14 846 / **1 776** | 469 |

* In der Reihe Domino 2×k (Teil A) + verstümmeltes 6×6 (Teil B, unlösbar) wird der Beweis von B (944 Knoten) einmal je Lösung von A wiederholt, wenn der Gleichstand A zuerst nimmt: k = 2, 4, 6, 8, 10 (2, 5, 13, 34, 89 Lösungen) ergibt 1 892, 4 735, 12 316, 32 216 und 84 335 Knoten; mit B zuerst nummeriert jeweils 944. Das ist ein Befund an dieser Reihe, nicht an jeder Summe mit unlösbarem Teil. **Hier entscheidet allein die Nummerierung** (bis zum 89,34-Fachen).
* In allen 36 ausgesuchten Summen (16 aus Dominos, Damen und verstümmelten Brettern, dazu 20 Paare aus den Sudokus mit den Zufalls-Seeds s und s + 20) ist die Knotenzahl der kleinsten Liste (A zuerst nummeriert) genau die einer der beiden Blockreihenfolgen: Sie verhält sich dort wie eine Reihenfolge der Teile, nicht unbedingt wie die bessere.
* **Springen gibt es auch** (5 500 Summen aus Zufallsaufgaben mit eingepflanzter Lösung): 3 935-mal genau eine Blockreihenfolge, 735-mal **weniger** Knoten als beide, 651-mal dazwischen, 179-mal **mehr** als beide (höchstens das 1,43-Fache der schlechteren). In den beiden Familien mit Optionsgröße 2 nie mehr als beide. Wer sagt, die kleinste Liste verliere den Fokus, muss beides nennen: Springen kann schaden und nützen; an den großen Abständen oben ist die falsche Reihenfolge der Teile schuld.
* **Falle „Die kleinste Liste ist immer die beste Wahl und spart Größenordnungen“:** Auf den neun Aufgaben oben (Damen 8 bis 12, die vier Pentomino-Rechtecke mit der kurzen Seite zuerst) sind es gegen die feste Folge nur das 1,72- bis 7,32-Fache (beim Sudoku im Median und beim 3×20 mit langer Seite zuerst dagegen Größenordnungen); bei 8, 10 und 12 Damen lag jeder der 23 vorgerechneten zufälligen Gleichstände unter der Nummernregel; bei 8 Damen + Domino 2×6 braucht sie 15 618 Knoten, die feste Folge mit A zuerst 6 104. **Gegenfalle:** Ohne sie ist nicht alles hoffnungslos (39 046 Knoten beim 3×20), und nicht jede feste Folge ist brauchbar (über 20 Millionen bei der langen Seite).

### Handrechnung

An der Handmatrix gibt es genau eine Lösung ({a c e} und {b d f}, die Optionen O2 und O6). Die vier Stufen setzen 6, 5, 4 und 3 Optionen: feste Folge O1, O2, O5, O6, O3, O4; mit Leer-Prüfung entfällt O4; mit Einer-Zügen folgt auf O2 sofort O6; die kleinste Liste beginnt mit e: O2, darauf als Einer-Zug f (O6, die Lösung); die zweite Option von e ist O8, danach ist a leer (Sackgasse). Unter allen 256 Teilmengen ist genau diese eine eine exakte Überdeckung.

Zwei Teile von Hand: ein Ring aus vier Items mit den Optionen {a b}, {a c}, {b d}, {c d} (2 Lösungen, 4 Knoten) und ein Dreieck {e f}, {e g}, {f g} (unlösbar, 2 Knoten). In einer Matrix: A zuerst nummeriert 8 = 4 + 2 · 2 Knoten, B zuerst 2.

## Ehrliche Grenzen

* Alle Zahlen sind an selbst gewählten Aufgaben, Nummerierungen und Wahlregeln gezählt. Ein allgemeiner Satz über „die kleinste Liste“ folgt daraus nicht.
* **Knoten sind keine Laufzeit.** Die Demo vergleicht keine Sekunden und keine Speicherzugriffe; c\* sagt nur, bei welchem Preis die Rechnung kippt.
* Das Sudoku ist an 40 minimalen Rätseln aus einem eigenen Erzeuger gemessen, dessen Eindeutigkeitsprüfung selbst die kürzeste Liste nutzt; über andere Rätselsammlungen ist nichts gesagt. Von den möglichen Nummerierungen sind nur zwei gemessen („Zellen zuerst“ und „Ziffern zuerst“), und die Kosten, der Gleichstand und die Sudoku-Paare nur mit den Zellen zuerst. Die Einer-Rolle sieht „naked singles“ (Zellen) und „hidden singles“ (Ziffern), aber keine „naked pairs“.
* Die Zerlegung in Anteile hängt an der Reihenfolge, in der die Prüfungen zugeschaltet werden, und beim Pentomino an der Nummerierung (gemessen: kurze Seite zuerst, V in einer Lage).
* Beim 6×10 sind die Zwischenstufen nicht gemessen; der zufällige Gleichstand ist bei 12 Damen und 4×15 nur mit 3 Zufalls-Seeds gemessen.
* Die 5 500 Zufallssummen sind kleine Zufallsaufgaben; ein von Hand gebautes Beispiel, in dem das Springen schadet, gibt es hier nicht.
* Die Bitmasken-Suche liest jede Liste neu. Ein Programm, das Listen nach Längen sortiert hält, läse anders (nicht gebaut).

## Befunde und Korrekturen gegenüber früheren Rechnungen

* **Gleichstand auch unter Einer-Listen.** Eine frühere Rechnung nahm unter mehreren Listen mit genau einer Option immer die kleinste Nummer, auch wenn sonst die größte oder eine zufällige gewinnen sollte. Hier gilt die Gleichstandsregel für alle kürzesten Listen. Dadurch ändern sich die Werte „größte Nummer“ bei den Damen (früher 1 187, 16 316, 326 742; jetzt gleich der kleinsten Nummer, wie es die Spiegelung verlangt) und beim 4×15 (früher 431 026, jetzt 431 095). Auch die zufälligen Gleichstände folgen jetzt dieser Regel (Sudoku-Spanne jetzt bis 3,23); mit ihr liegen bei den Damen alle 23 vorgerechneten zufälligen Gleichstände unter der Nummernregel. Die alten Werte „größte Nummer“ sind mit der alten Einer-Regel nachgerechnet (`test_claims.py`).
* **Bei den 40 Sudokus kommt der große Faktor vom Prüfen, nicht vom Verzweigen.** Eine frühere Deutung („5-mal weniger Knoten, wenn nach allen Item-Arten verzweigt werden darf“) hatte drei Dinge zugleich abgeschaltet. Richtig ist: Der Faktor kommt daher, dass die Ziffern-Items auf leere und einelementige Listen geprüft werden; bei gleicher Verzweigungsmenge (nur Zellen) ist es je Rätsel im Median das 5,06-Fache mit den Zellen zuerst und das 5,10-Fache mit den Ziffern-Items zuerst.
* **Gleiche Knotenzahl beim Verzweigen nur mit „Zellen zuerst“.** Eine frühere Fassung sagte ohne Bedingung, nach den Ziffern-Items zu verzweigen ändere bei den 40 Sudokus nichts. Das ist mit den Zellen zuerst nummeriert gemessen (40 von 40); mit den Ziffern-Items zuerst sind es 17 von 40 (nur nach den Zellen: in 15 Rätseln weniger, in 8 mehr Knoten). Auch die Mediane der festen Folge mit beiden Prüfungen (74,5 bzw. 79,5) und der kleinsten Liste (68,5 bzw. 75,5) hängen an der Nummerierung.
* **„Felder und Teile statt nur Felder bringt das 1,25-Fache“** (3×20) gilt nur mit der vollen Optionsmenge. Mit gestrichenen Optionen sind es das 9,97-Fache (Prüfungen weiter über alle) bzw. das 15,52-Fache (nur Felder in allen Rollen).
* **Mehr als das Springen.** Die große Verschwendung an den Summen oben kommt von der falschen Reihenfolge der Teile; Springen kommt vor und wirkt in beide Richtungen. Das ist eine Messung an diesen Summen, keine Aussage über die Beispiele in Knuths Text.

## Code-Struktur

Der Kern (`itw_core.py`, `itw_instanzen.py`, `itw_links.py`, `itw_rng.py`) ist eine Kopie aus [algorithmus-x-demo](https://github.com/sebastian-hanisch/algorithmus-x-demo) mit geänderten Importzeilen; `tests/test_kopie.py` vergleicht ihn mit der Quelle, wenn sie neben diesem Repo liegt. Alle eigenen Regeln stehen in eigenen Modulen, nur mit der Standardbibliothek:

* `itw_wahl.py`: `laengen`, `leere_liste`, `einer_item`, `gleichstand_wahl`, `verzweigungs_item`, `waehle` (setzt sie zusammen), `Rollen`; `pruefe_voraussetzung`, `klassen_sind_gleichwertig`.
* `itw_suche.py`: `suche` (Rekursion aus den Einheiten, mit `core.Counter` für Budget und Fälle), `leiter_lauf`, `aufzeichnung`.
* `itw_dlx.py`: `ZaehlMatrix` (Unterklasse der kopierten Links mit austauschbarer Wahl), `messe`, `break_even`.
* `itw_summe.py`: `summe`, `block_regel` (Wahlregel für `core.solve`), `blockformel`.
* `itw_sudoku.py`: Sudoku und lateinische Quadrate, `ziffern_zuerst` (zweite Nummerierung); `itw_aufgaben.py`: Handmatrix, Ring, Dreieck, verstümmelte Bretter, gestrichene Pentomino-Optionen, Zufallsaufgaben; `itw_laeufe.py`: die Läufe, die App und Messwerkzeug teilen.

## Tests

301 Tests, Laufzeit seriell etwa zwei Minuten:

* **Handrechnung je Einheit** an der Handmatrix und an Ring und Dreieck (`test_einheiten.py`), Randfälle (`test_edge_cases.py`).
* **Orakel** (`test_oracle_item_wahl.py`): Lösungsmengen jeder Wahl gegen alle Teilmengen (auf 150 Zufallsaufgaben mit sekundären Items); Knoten, Reihenfolge der gesetzten Optionen und gelesene Längen gegen eine zweite Suche auf Python-Mengen; Dancing-Links-Zähler gegen eine Rechnung allein aus Mengen; Blockformel; Sudokus gegen einen Rückwärtsverfolger (eindeutig und minimal an Stichproben); Zählwerte n Damen (OEIS A000170), Domino 4×4, Pentomino 3×20; der Vergleichswert 71 191.
* **Eigenschaften** (`test_eigenschaften_item_wahl.py`): Optionsfolge ändert weder Knoten noch Lösungen; jede zulässige Rollenbelegung liefert dieselben Lösungen; ohne die Voraussetzung gehen Lösungen verloren; die Damen-Spiegelung; gleicher Zufalls-Seed in zwei Prozessen.
* **Claims** (`test_claims.py`): die Zahlen dieses README. Alles, was schnell genug ist, wird neu gerechnet; die übrigen Werte werden gegen `itw_messungen.json` geprüft, und diese Datei prüft `python tools/itw_make_messungen.py --check` (mehrere Minuten).
* **Verdikte, Presets, Layout, AppTest** (jede Auswahl jedes Experiments, jeder Zustand, jedes Preset) und **Kopie des Kerns**.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App mit sechs Experimenten |
| `itw_core.py`, `itw_instanzen.py`, `itw_links.py`, `itw_rng.py` | Kopie des Kerns der Einstiegsdemo |
| `itw_wahl.py` | die Wahl in Einheiten, Voraussetzung |
| `itw_suche.py` | Algorithmus X mit drei Rollen |
| `itw_dlx.py` | Zähler für Aushängungen und gelesene Längen |
| `itw_summe.py` | zwei Aufgaben in einer, blockweise Wahl |
| `itw_sudoku.py` | Sudoku-Erzeuger und lateinische Quadrate |
| `itw_aufgaben.py` | Aufgaben der App |
| `itw_laeufe.py` | gemeinsame Läufe von App, Tests und Messwerkzeug |
| `itw_evaluation.py` | Verdikte als reine Funktionen, Zahlformate |
| `itw_visualization.py` | Plotly-Abbildungen und Tabellen |
| `itw_pdf_export.py` | PDF zu Experiment 1 |
| `itw_constants.py`, `itw_presets.py`, `itw_layout.py` | Grenzen und Presets, Permalink, fester Kopf |
| `itw_messungen.json` | vorgerechnete Werte |
| `tools/itw_make_messungen.py` | Erzeuger der vorgerechneten Werte mit `--check` |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit; dazu pytest |
| `tests/` | siehe oben |

## Bewusst nicht umgesetzt

* Regeln, die Gewichte lernen oder Items bevorzugen („sharp preference“, WTD, FRB, die Knuth zugeschrieben werden; Vorabheft nicht eingesehen), auch als Mittel gegen das Springen.
* Stärkere Konsistenz als Einer-Züge (etwa „naked pairs“ oder die Mengenargumente der [alldifferent-demo](https://github.com/sebastian-hanisch/alldifferent-demo)). Die Zerlegung „Propagation und Verzweigungsregel“ für SAT zeigt [sat-phasenuebergang-demo](https://github.com/sebastian-hanisch/sat-phasenuebergang-demo); die Knoten hier und die Zahlen dort werden nicht verglichen.
* Das Streichen von Optionen und die Symmetriebrechung als eigenes Thema ([ueberdeckung-modellieren-demo](https://github.com/sebastian-hanisch/ueberdeckung-modellieren-demo)); hier dient das Streichen nur als zweites Beispiel für die Mengenfrage.
* Ein Schätzer für Baumgrößen, um Regeln vorab zu vergleichen ([knuth-schaetzer-demo](https://github.com/sebastian-hanisch/knuth-schaetzer-demo)).
* Zerlegung in unabhängige Teile oder Merken gleicher Teilaufgaben ([ueberdeckung-merken-demo](https://github.com/sebastian-hanisch/ueberdeckung-merken-demo)).
* Zeitmessungen und Speicherzugriffe.

## Lokal ausführen

Entwickelt und getestet mit Python 3.14; die CI läuft mit Python 3.12.

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, pandas und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Exakte Überdeckung: von der Suche zu den Kosten](https://sebastianhanisch.net/konzepte-exakte-ueberdeckung.html).
