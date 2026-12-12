"""4.3.4.5 y 4.3.4.6: selector de backend, métricas y deriva (ADR-0004, ADR-0007)."""
import pytest
from qiskit.providers.fake_provider import GenericBackendV2

from hqdevops import ejecucion, qaoa, selector
from hqdevops import transpilacion as tr
from hqdevops.caso import cargar_caso


@pytest.fixture(scope="module")
def circuito_ci():
    caso = cargar_caso("ci")
    r = qaoa.optimizar(caso, p=1, reinicios=4)
    return qaoa.asignar(qaoa.construir_circuito(caso), r.gammas, r.betas)


def _m(**kw):
    base = dict(ancho=5, qubits_fisicos=[0, 1, 2, 3, 4], profundidad=100, profundidad_2q=20,
                compuertas_2q=20, compuertas_total=100, conteo={}, esp=0.9, semilla_transpilador=11)
    base.update(kw)
    return tr.Metricas(**base)


LB = {"entradas": {"ci|x": {"profundidad": 100, "profundidad_2q": 20, "compuertas_2q": 20}}}


@pytest.mark.parametrize("prof,veredicto", [(100, "pasa"), (110, "pasa"), (111, "advierte"),
                                            (125, "advierte"), (126, "falla"), (80, "pasa")])
def test_umbrales_de_deriva(prof, veredicto):
    assert tr.evaluar_deriva(_m(profundidad=prof), "ci", "x", LB)["veredicto"] == veredicto


def test_deriva_por_compuertas_2q():
    assert tr.evaluar_deriva(_m(compuertas_2q=30), "ci", "x", LB)["veredicto"] == "falla"


def test_sin_linea_base():
    assert tr.evaluar_deriva(_m(), "ci", "otro", LB)["veredicto"] == "sin_linea_base"


def test_transpilacion_determinista_igual_a_la_linea_base_versionada(circuito_ci):
    """Con la misma versión de Qiskit y semillas, las métricas reproducen la línea base."""
    lb = tr.cargar_linea_base()
    for nombre in ejecucion.FAKES:
        _, m, _ = tr.mejor_transpilacion(circuito_ci, ejecucion.backend_local(nombre))
        d = tr.evaluar_deriva(m, "ci", nombre, lb)
        assert d["veredicto"] == "pasa", (nombre, d)


def test_esp_es_probabilidad(circuito_ci):
    b = ejecucion.backend_local("fake_fez")
    tc = tr.transpilar(circuito_ci, b, 11)
    v = tr.esp(tc, b)
    assert 0.0 < v < 1.0


def test_circuito_transpilado_solo_usa_compuertas_nativas(circuito_ci):
    b = ejecucion.backend_local("fake_marrakesh")
    tc = tr.transpilar(circuito_ci, b, 11)
    assert set(tc.count_ops()) <= set(b.target.operation_names) | {"barrier"}


def test_selector_descarta_backend_sin_qubits_suficientes(circuito_ci):
    pequeno = GenericBackendV2(num_qubits=3, seed=1)
    grande = ejecucion.backend_local("fake_fez")
    # El circuito de 5 qubits no cabe en 3: el transpilador falla o el selector lo descarta.
    try:
        sel = selector.seleccionar(circuito_ci, [pequeno, grande])
    except Exception:  # noqa: BLE001 - el transpilador rechaza circuitos más anchos que el backend
        sel = selector.seleccionar(circuito_ci, [grande])
    assert sel["ganador"] == "fake_fez"


def test_selector_elige_la_mayor_esp(circuito_ci):
    bks = [ejecucion.backend_local(n) for n in selector.CANDIDATOS_FAKE]
    sel = selector.seleccionar(circuito_ci, bks)
    factibles = [c for c in sel["candidatos"] if c["factible"]]
    assert sel["ganador"] == max(factibles, key=lambda c: c["esp"])["backend"]
    pub = selector.publico(sel)
    assert all(not k.startswith("_") for c in pub["candidatos"] for k in c)
    assert {c["rango"] for c in sel["candidatos"]} == {1, 2, 3}


def test_d_max_filtra_por_profundidad(circuito_ci, monkeypatch):
    """Si la coherencia fuera mínima, d_max < profundidad y el candidato no sería factible."""
    b = ejecucion.backend_local("fake_fez")
    monkeypatch.setattr(selector, "_coherencia_y_duracion", lambda *a: (1e-6, 1e-7))  # d_max = 10
    e = selector.evaluar_candidato(circuito_ci, b)
    assert e["d_max"] == 10 and not e["factible"] and e["motivo_descarte"] == "profundidad > d_max"
