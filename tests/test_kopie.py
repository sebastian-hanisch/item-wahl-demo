"""Die kopierten Kernmodule stimmen mit der Quelle in `algorithmus-x-demo` überein (übersprungen, wenn die Quelle nicht
neben diesem Repo liegt). Erlaubt sind nur der Herkunftskopf und die geänderten Importzeilen."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
QUELLE = ROOT.parent / "algorithmus-x-demo"
MODULE = ("core", "instanzen", "links", "rng")


@pytest.mark.parametrize("name", MODULE)
def test_kopie_stimmt_mit_der_quelle_ueberein_falls_vorhanden(name):
    quelle = QUELLE / f"axu_{name}.py"
    if not quelle.exists():
        pytest.skip("algorithmus-x-demo liegt nicht neben diesem Repo")
    erwartet = quelle.read_text(encoding="utf-8").replace("from axu_core import", "from itw_core import")
    kopie = (ROOT / f"itw_{name}.py").read_text(encoding="utf-8").split("\n")
    assert kopie[0].startswith(f"# Kopie von axu_{name}.py aus https://github.com/sebastian-hanisch/algorithmus-x-demo")
    assert all(zeile.startswith("#") for zeile in kopie[:3])
    assert "\n".join(kopie[3:]) == erwartet
