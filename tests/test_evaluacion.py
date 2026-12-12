"""4.3.4.3: la prueba χ² debe aceptar muestras correctas y detectar muestras erróneas."""
import numpy as np
import pytest

from hqdevops import evaluacion, qaoa
from hqdevops.caso import cargar_caso, z_a_cadena


def _conteos_qiskit(muestras: np.ndarray, n: int) -> dict:
    """Enteros z -> claves estilo Qiskit (qubit 0 a la derecha)."""
    vals, cuentas = np.unique(muestras, return_counts=True)
    return {format(int(z), f"0{n}b"): int(c) for z, c in zip(vals, cuentas, strict=True)}


@pytest.fixture(scope="module")
def ci():
    caso = cargar_caso("ci")
    r = qaoa.optimizar(caso, p=1, reinicios=4)
    return caso, qaoa.probabilidades_exactas(caso, r.gammas, r.betas)


def test_chi2_tasa_de_falsos_rechazos_cercana_a_alfa(ci):
    """Con muestras de la distribución correcta, el rechazo debe ocurrir ≈ α de las veces."""
    caso, p = ci
    rng = np.random.default_rng(123)
    rechazos = sum(
        evaluacion.prueba_chi2(_conteos_qiskit(rng.choice(2**caso.n, 4000, p=p), caso.n), p, 0.05)["rechaza_h0"]
        for _ in range(200))
    assert rechazos / 200 <= 0.10  # α = 0,05 con margen por tamaño de muestra


def test_chi2_detecta_un_error_de_signo_en_el_circuito(ci):
    """Potencia: muestras de otro circuito (β con signo cambiado) deben rechazarse."""
    caso, p = ci
    r = qaoa.optimizar(caso, p=1, reinicios=4)
    q = qaoa.probabilidades_exactas(caso, r.gammas, [-b for b in r.betas])
    rng = np.random.default_rng(5)
    conteos = _conteos_qiskit(rng.choice(2**caso.n, 4000, p=q), caso.n)
    assert evaluacion.prueba_chi2(conteos, p, 0.01)["rechaza_h0"]


def test_resumen_con_distribucion_conocida():
    caso = cargar_caso("ci")
    opt = caso.soluciones_optimas[0]  # nodo 0 a la izquierda
    clave_qiskit = opt[::-1]          # Qiskit: nodo 0 a la derecha
    r = evaluacion.resumen(caso, {clave_qiskit: 3, "00000": 1})
    assert r["mejor_asignacion"] == opt and r["mejor_es_optimo"]
    assert r["prob_optimo"] == pytest.approx(0.75)
    assert r["corte_esperado"] == pytest.approx(0.75 * caso.corte_maximo)


def test_fidelidad_hellinger_extremos(ci):
    caso, p = ci
    exacta = {format(z, f"0{caso.n}b"): float(p[z]) for z in range(2**caso.n)}
    assert evaluacion.fidelidad_hellinger(exacta, p) == pytest.approx(1.0, abs=1e-9)
    z_min = int(np.argmin(p))
    assert evaluacion.fidelidad_hellinger({format(z_min, f"0{caso.n}b"): 1.0}, p) == pytest.approx(p[z_min], abs=1e-6)


def test_resumen_acepta_cuasi_probabilidades_negativas():
    caso = cargar_caso("ci")
    opt = caso.soluciones_optimas[0][::-1]
    r = evaluacion.resumen(caso, {opt: 1.02, "00000": -0.02})
    assert r["mejor_asignacion"] == z_a_cadena(int(opt, 2), caso.n)
