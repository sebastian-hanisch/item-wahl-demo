"""PDF-Bericht zu Experiment 1 (fpdf2, Kernschrift Helvetica): Stufe, Verdikt, Ablauf als Tabelle und die Lösungen.
Wird erst auf Klick erzeugt."""

from __future__ import annotations

from fpdf import FPDF

# Zeichen außerhalb von Latin-1, die die Kernschriften nicht können
REPLACEMENTS = {"„": '"', "“": '"', "”": '"', "–": "-", "—": "-", "…": "...", "→": "->", "▶": "", "✓": "ja", "€": "EUR"}


def latin1(text: str) -> str:
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


def build_pdf(title: str, stufe: str, verdict: str, rows: list[tuple[str, str, str, str, str, str]], solutions: list[str]) -> bytes:
    """`rows`: (Schritt, Tiefe, gewähltes Item, Grund, Fall, gesetzte Option); `solutions`: je Lösung eine Zeile."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(0, 8, latin1(title), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, latin1(f"Stufe der Wahl: {stufe}"), new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(0, 6, latin1(verdict.replace("**", "")), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    widths = (18, 14, 32, 34, 30, 30)
    headers = ("Schritt", "Tiefe", "gewähltes Item", "Grund", "Fall", "gesetzte Option")
    pdf.set_font("Helvetica", "B", 10)
    for width, header in zip(widths, headers):
        pdf.cell(width, 6, latin1(header), border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 10)
    for row in rows:
        for width, value in zip(widths, row):
            pdf.cell(width, 6, latin1(value), border=1)
        pdf.ln()
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 11)
    pdf.multi_cell(0, 6, "Lösungen (gesetzte Optionen)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for line in solutions:
        pdf.multi_cell(0, 5, latin1(line), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
