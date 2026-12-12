import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))


@pytest.fixture(scope="session")
def raiz() -> Path:
    return RAIZ


@pytest.fixture(scope="session")
def evidencia_ci(tmp_path_factory):
    """Una ejecución completa E1..E9 en la escala CI (≈ 6 s), compartida por varias pruebas."""
    from hqdevops import flujo
    return flujo.ejecutar("ci", directorio=tmp_path_factory.mktemp("evidencias"))
