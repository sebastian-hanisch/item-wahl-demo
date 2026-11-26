"""Jede Auswahl jedes Experiments, jede Stufe und jeder Zustand: kein Fehler, kein rotes Verdikt, Kennzahlen wie gerechnet."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import itw_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    _ok(at)
    return at


def _ok(at):
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def _text(at):
    teile = [m.value for m in at.markdown]
    for art in (at.success, at.info, at.warning):
        teile += [m.value for m in art]
    teile += [c.value for c in at.caption]
    teile += [f"{m.label}: {m.value}" for m in at.metric]
    return "\n".join(teile)


def test_experiment1_jede_stufe_und_jeder_zustand():
    at = _app()
    zustaende = {"fest": 7, "fest+leer": 6, "fest+leer+einer": 5, "kleinste": 4}
    for stufe, n in zustaende.items():
        at.radio(key="e1_stufe").set_value(stufe).run()
        _ok(at)
        for schritt in range(1, n + 1):
            at.slider(key="e1_step").set_value(schritt).run()
            _ok(at)
            assert f"Zustand {schritt} von {n}" in _text(at)
    assert "6, 5, 4, 3 Knoten" in _text(at)


def test_experiment1_schritt_wird_begrenzt():
    at = _app()
    at.slider(key="e1_step").set_value(7).run()
    at.radio(key="e1_stufe").set_value("kleinste").run()
    _ok(at)
    assert "Zustand 1 von 4" in _text(at)


def test_experiment1_permalink_mit_zu_grossem_schritt():
    at = AppTest.from_file(APP, default_timeout=300)
    at.query_params["stufe"] = "kleinste"
    at.query_params["schritt"] = "7"
    at.run()
    _ok(at)
    assert at.slider(key="e1_step").value == 4 and "Zustand 4 von 4" in _text(at)


def test_pdf_knopf_erzeugt_den_download():
    at = _app()
    at.button(key="pdf_button").click().run()
    _ok(at)
    assert at.get("download_button")


@pytest.mark.parametrize("key", C.E2_TASKS)
def test_experiment2_jede_aufgabe(key):
    at = _app()
    at.selectbox(key="e2").set_value(key).run()
    _ok(at)
    assert "1,72- bis 7,32-Fache" in _text(at)


@pytest.mark.parametrize("zweig", list(C.MENGEN))
@pytest.mark.parametrize("leer", list(C.MENGEN))
@pytest.mark.parametrize("eins", list(C.MENGEN))
def test_experiment3_jede_belegung(zweig, leer, eins):
    at = _app()
    at.radio(key="e3_zweig").set_value(zweig)
    at.radio(key="e3_leer").set_value(leer)
    at.radio(key="e3_eins").set_value(eins).run()
    _ok(at)


@pytest.mark.parametrize("familie", C.E3_FAMILIEN)
def test_experiment3_jede_familie(familie):
    at = _app()
    at.selectbox(key="e3_familie").set_value(familie).run()
    _ok(at)


@pytest.mark.parametrize("seed", [1, 2, 14, 40])
def test_experiment3_raetsel(seed):
    at = _app()
    at.slider(key="e3_raetsel").set_value(seed).run()
    _ok(at)


@pytest.mark.parametrize("task", C.E4_TASKS)
def test_experiment4_jede_aufgabe_und_nummerierung(task):
    at = _app()
    at.selectbox(key="e4_task").set_value(task).run()
    _ok(at)
    at.radio(key="e4_num").set_value("lang").run()
    _ok(at)
    assert "mehr als 20 000 000" in _text(at)
    at.number_input(key="e4_seed").set_value(12345).run()
    _ok(at)
    at.button(key="seed_button").click().run()
    _ok(at)


@pytest.mark.parametrize("task", C.E5_TASKS)
@pytest.mark.parametrize("abbruch", list(C.ABBRUCH))
def test_experiment5_jede_aufgabe_und_jeder_abbruch(task, abbruch):
    at = _app()
    at.selectbox(key="e5_task").set_value(task)
    at.radio(key="e5_abbruch").set_value(abbruch).run()
    _ok(at)


@pytest.mark.parametrize("teil", list(C.TEILE))
def test_experiment6_jeder_teil_in_beiden_rollen(teil):
    at = _app()
    at.selectbox(key="e6_a").set_value(teil)
    at.selectbox(key="e6_b").set_value("m6").run()
    _ok(at)
    at.selectbox(key="e6_a").set_value("dom24")
    at.selectbox(key="e6_b").set_value(teil).run()
    _ok(at)


@pytest.mark.parametrize("regel", list(C.FOKUS_REGELN))
@pytest.mark.parametrize("zuerst", list(C.FOKUS_ZUERST))
def test_experiment6_jede_regel(regel, zuerst):
    at = _app()
    at.radio(key="e6_regel").set_value(regel)
    at.radio(key="e6_nummer").set_value(zuerst).run()
    _ok(at)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    _ok(at)
