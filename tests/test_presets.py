"""Presets: vollständig, gültige Werte, Standard-Preset = Standardeinstellungen; Permalink begrenzt oder verwirft."""

import pytest

import itw_aufgaben as A
import itw_constants as C
import itw_presets as P
from itw_suche import STUFEN, aufzeichnung


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_valid():
    for name, preset in C.PRESETS.items():
        for key, value in preset.items():
            assert P.parse_value(P.SETTING_SPECS[key], value) == value, (name, key)


def test_default_preset_equals_the_default_settings():
    first = next(iter(C.PRESETS.values()))
    assert {key: spec.default for key, spec in P.SETTING_SPECS.items()} == first


def test_presets_differ_from_each_other():
    values = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(values) == len(set(values))


def test_every_task_has_a_label():
    for key in set(C.E2_TASKS) | set(C.E3_FAMILIEN) | set(C.E4_TASKS):
        assert key in C.TASK_LABELS, key


@pytest.mark.parametrize("key", sorted(C.TEILE))
def test_every_fokus_part_can_be_built(key):
    assert A.aufgabe(key).problem.n_options > 0


def test_step_limit_covers_the_longest_trace():
    assert max(len(aufzeichnung(A.handmatrix().problem, s).frames) for s in STUFEN) == C.E1_STEP_MAX


@pytest.mark.parametrize("key, raw, expected", [
    ("e1_step", "99", 7), ("e1_step", "-3", 1), ("e4_seed", "123", 123), ("e4_seed", "0", 1), ("e4_seed", "abc", None),
    ("e3_raetsel", "99", 40), ("e2", "sudoku", "sudoku"), ("e2", "dom99", None), ("e3_zweig", "eng", "eng"),
    ("e3_zweig", "halb", None), ("e6_a", "m6", "m6"),
])
def test_permalink_values_are_bounded_or_rejected(key, raw, expected):
    assert P.parse_value(P.SETTING_SPECS[key], raw) == expected


def test_url_parameter_names_are_unique():
    names = [spec.url_param for spec in P.SETTING_SPECS.values()]
    assert len(names) == len(set(names))
