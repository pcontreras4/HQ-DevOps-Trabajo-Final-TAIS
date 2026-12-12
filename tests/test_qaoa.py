"""RF-02 y 4.3.4.3: verificación del circuito y del simulador exacto."""
import numpy as np
import pytest
from qiskit.quantum_info import Statevector

from hqdevops import qaoa
from hqdevops.caso import cargar_caso


@pytest.mark.parametrize("escala", ["ci", "demo"])
@pytest.mark.parametrize("p", [1, 2])
def test_simulador_numpy_coincide_con_qiskit(escala, p):
    """Dos implementaciones independientes deben dar el mismo estado."""
    caso = cargar_caso(escala)
    rng = np.random.default_rng(7)
    for _ in range(3):
        g, b = rng.uniform(0, 6, p), rng.uniform(0, np.pi / 2, p)
        qc = qaoa.asignar(qaoa.construir_circuito(caso, p=p, medir=False), g, b)
        ref = Statevector(qc).probabilities()
        assert np.allclose(qaoa.probabilidades_exactas(caso, g, b), ref, atol=1e-12)


def test_estado_normalizado():
    caso = cargar_caso("demo")
    psi = qaoa.estado_qaoa(caso, [1.1], [0.3])
    assert np.linalg.norm(psi) == pytest.approx(1.0)


@pytest.mark.parametrize("g,b", [(0.0, 0.7), (2.5, 0.0)])
def test_sin_capa_efectiva_el_corte_esperado_es_la_mitad(g, b):
    """Con γ = 0 o β = 0 la distribución es uniforme: cada arista se corta con prob. 1/2."""
    caso = cargar_caso("demo")
    assert qaoa.corte_esperado(caso, [g], [b]) == pytest.approx(caso.peso_total / 2)


def test_circuito_independiente_del_hardware():
    qc = qaoa.construir_circuito(cargar_caso("release"), p=2)
    assert set(qc.count_ops()) <= {"h", "rzz", "rx", "measure", "barrier"}
    assert qc.num_qubits == 18
    assert qc.count_ops()["rzz"] == 2 * 27


def test_optimizacion_reproducible_y_supera_el_azar():
    caso = cargar_caso("ci")
    r1 = qaoa.optimizar(caso, p=1, reinicios=4, semilla=1)
    r2 = qaoa.optimizar(caso, p=1, reinicios=4, semilla=1)
    assert r1.gammas == r2.gammas and r1.betas == r2.betas
    assert r1.ratio_esperado > 0.5 + 0.2  # el azar da exactamente 0,5 · W / C_max ≈ 0,665
    assert r1.corte_esperado == pytest.approx(qaoa.corte_esperado(caso, r1.gammas, r1.betas))


def test_p2_con_interp_no_empeora_p1():
    caso = cargar_caso("ci")
    r1 = qaoa.optimizar(caso, p=1, reinicios=4)
    r2 = qaoa.optimizar(caso, p=2, reinicios=4, inicial=(r1.gammas, r1.betas))
    assert r2.corte_esperado >= r1.corte_esperado - 1e-6


def test_interp():
    """INTERP (Zhou et al., 2020): x_i^(p+1) = (i-1)/p · x_(i-1) + (p-i+1)/p · x_i."""
    # p=1 -> 2: i=1: 0·0 + 1·a = a ; i=2: 1·a + 0·0 = a
    assert np.allclose(qaoa._interp([2.0], 2), [2.0, 2.0])
    v = qaoa._interp([1.0, 3.0], 3)
    # i=1: 0*v0 + 1*v1 = 1 ; i=2: 1/2*v1 + 1/2*v2 = 2 ; i=3: v2 + 0 = 3
    assert np.allclose(v, [1.0, 2.0, 3.0])
    with pytest.raises(ValueError):
        qaoa._interp([1.0], 3)


def test_parametros_dentro_de_cotas():
    caso = cargar_caso("demo")
    r = qaoa.optimizar(caso, p=1, reinicios=3)
    w_min = min(w for *_, w in caso.aristas)
    assert 0 <= r.gammas[0] <= np.pi / w_min + 1e-9
    assert 0 <= r.betas[0] <= np.pi / 2 + 1e-9
