"""Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste) und Zufalls-Seed-Button. Die Regler stehen bei den
Experimenten; die Presets setzen sie alle."""

import random
from dataclasses import dataclass

import streamlit as st

import itw_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


def _choice(url_param, key, choices):
    return SettingSpec(url_param, str, C.PRESETS["Handmatrix"][key], choices=tuple(choices))


def _zahl(url_param, key, lo, hi):
    return SettingSpec(url_param, int, C.PRESETS["Handmatrix"][key], lo, hi)


SETTING_SPECS = {
    "e1_stufe": _choice("stufe", "e1_stufe", C.STUFEN_LABELS),
    "e1_step": _zahl("schritt", "e1_step", 1, C.E1_STEP_MAX),
    "e2": _choice("leiter", "e2", C.E2_TASKS),
    "e3_raetsel": _zahl("raetsel", "e3_raetsel", C.SUDOKU_SEED_MIN, C.SUDOKU_SEED_MAX),
    "e3_zweig": _choice("zweig", "e3_zweig", C.MENGEN),
    "e3_leer": _choice("leer", "e3_leer", C.MENGEN),
    "e3_eins": _choice("einer", "e3_eins", C.MENGEN),
    "e3_familie": _choice("menge", "e3_familie", C.E3_FAMILIEN),
    "e4_num": _choice("seite", "e4_num", C.NUMMERIERUNGEN),
    "e4_task": _choice("gleich", "e4_task", C.E4_TASKS),
    "e4_seed": _zahl("seed", "e4_seed", C.SEED_MIN, C.SEED_MAX),
    "e5_task": _choice("kosten", "e5_task", C.E5_TASKS),
    "e5_abbruch": _choice("abbruch", "e5_abbruch", C.ABBRUCH),
    "e6_a": _choice("a", "e6_a", C.TEILE),
    "e6_b": _choice("b", "e6_b", C.TEILE),
    "e6_nummer": _choice("nummer", "e6_nummer", C.FOKUS_ZUERST),
    "e6_regel": _choice("regel", "e6_regel", C.FOKUS_REGELN),
}
PRESET_KEYS = {key: key for key in SETTING_SPECS}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def parse_value(spec: SettingSpec, raw):
    """Ein Wert aus der Adresszeile: umgewandelt, auf die Grenzen begrenzt; ungültig ergibt None."""
    try:
        value = spec.caster(raw)
    except (ValueError, TypeError):
        return None
    if spec.choices is not None and value not in spec.choices:
        return None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = parse_value(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key in C.PRESETS[name]:
            st.session_state[state_key] = C.PRESETS[name][key]


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel in alle Experimente laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def reset_step():
    """Beim Wechsel der Stufe in Experiment 1 beginnt der Ablauf von vorn."""
    st.session_state["e1_step"] = 1


def randomize_seed():
    st.session_state["e4_seed"] = random.randint(C.SEED_MIN, C.SEED_MAX)
