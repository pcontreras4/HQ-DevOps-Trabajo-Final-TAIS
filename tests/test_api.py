"""RF-06: contrato de la API REST."""
import json
import shutil

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def cliente(evidencia_ci, tmp_path_factory):
    from api import datos, main
    d = tmp_path_factory.mktemp("ev_api")
    shutil.copy(evidencia_ci["_ruta"], d)
    datos.DIR_EVIDENCIAS = d
    return TestClient(main.app)


def test_salud(cliente):
    assert cliente.get("/api/salud").json()["estado"] == "ok"


def test_casos(cliente):
    casos = cliente.get("/api/casos").json()
    assert [c["num_nodos"] for c in casos] == [5, 10, 18]
    assert cliente.get("/api/casos/demo").json()["num_nodos"] == 10
    assert cliente.get("/api/casos/otra").status_code == 422


def test_trazabilidad_nueve_etapas(cliente):
    t = cliente.get("/api/trazabilidad").json()
    assert [e["id"] for e in t] == [f"E{i}" for i in range(1, 10)]
    assert all(e["fase_cap4"] and e["adr"] for e in t)


def test_evidencias_y_resultados(cliente, evidencia_ci):
    lista = cliente.get("/api/evidencias").json()
    assert lista[0]["id"] == evidencia_ci["id"] and lista[0]["aprobado"]
    assert cliente.get(f"/api/evidencias/{evidencia_ci['id']}").json()["id"] == evidencia_ci["id"]
    assert cliente.get("/api/evidencias/ultima/ci").json()["escala"] == "ci"
    assert cliente.get("/api/evidencias/ultima/release").status_code == 404
    assert cliente.get("/api/evidencias/no-existe").status_code == 404
    res = cliente.get("/api/resultados").json()
    assert res[0]["escala"] == "ci" and res[0]["ratio_sin_mitigar"] > 0.85


def test_release_no_se_puede_lanzar_desde_la_api(cliente):
    assert cliente.post("/api/ejecuciones", json={"escala": "release"}).status_code == 422


def test_ejecucion_ci_desde_la_api(cliente):
    r = cliente.post("/api/ejecuciones", json={"escala": "ci"})
    assert r.status_code == 201 and r.json()["aprobado"]


def test_panel_servido(cliente):
    r = cliente.get("/panel/")
    assert r.status_code == 200 and "HQ-DevOps" in r.text


def test_openapi_publicado(cliente):
    rutas = cliente.get("/openapi.json").json()["paths"]
    assert {"/api/casos", "/api/evidencias", "/api/ejecuciones", "/api/trazabilidad"} <= set(rutas)


def test_panel_estatico(tmp_path, evidencia_ci, raiz):
    import subprocess
    import sys
    ev = tmp_path / "ev"
    ev.mkdir()
    shutil.copy(evidencia_ci["_ruta"], ev)
    r = subprocess.run([sys.executable, "scripts/construir_panel.py", "--salida", str(tmp_path / "sitio"),
                        "--evidencias", str(ev)], cwd=raiz, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    datos = tmp_path / "sitio" / "datos"
    assert json.loads((datos / "ultima_ci.json").read_text())["id"] == evidencia_ci["id"]
    assert (tmp_path / "sitio" / "index.html").exists()
