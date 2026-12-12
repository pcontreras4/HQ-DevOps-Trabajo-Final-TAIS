"""RF-01, RF-03, RNF-06: datos del caso y MaxCut clásico."""
import itertools
import json
import subprocess
import sys

import pytest

from hqdevops.caso import ESCALAS, cadena_a_z, cadena_qiskit_a_z, cargar_caso, z_a_cadena


def test_datos_reproducibles_byte_a_byte(raiz):
    r = subprocess.run([sys.executable, "scripts/generar_caso.py", "--verificar"],
                       cwd=raiz, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("escala", list(ESCALAS))
def test_optimo_del_json_coincide_con_fuerza_bruta_independiente(escala):
    """El óptimo del JSON (calculado en Python puro) coincide con NumPy."""
    caso = cargar_caso(escala)
    mejor, optimos = caso.fuerza_bruta()
    assert mejor == pytest.approx(caso.corte_maximo, abs=1e-9)
    assert sorted(z_a_cadena(z, caso.n) for z in optimos) == sorted(caso.soluciones_optimas)


@pytest.mark.parametrize("escala", list(ESCALAS))
def test_corte_mas_interferencia_es_peso_total(escala):
    caso = cargar_caso(escala)
    for z in range(0, 2**caso.n, max(1, 2**caso.n // 257)):
        assert caso.corte(z) + caso.interferencia(z) == pytest.approx(caso.peso_total)


@pytest.mark.parametrize("escala", list(ESCALAS))
def test_vector_cortes_coincide_con_corte_escalar(escala):
    caso = cargar_caso(escala)
    v = caso.vector_cortes()
    for z in range(0, 2**caso.n, max(1, 2**caso.n // 101)):
        assert v[z] == pytest.approx(caso.corte(z))


def test_simetria_de_canales():
    """Intercambiar A y B no cambia el corte."""
    caso = cargar_caso("demo")
    todos = 2**caso.n - 1
    for z in range(0, 2**caso.n, 37):
        assert caso.corte(z) == pytest.approx(caso.corte(z ^ todos))


def test_conversiones_de_bits():
    for z in range(32):
        assert cadena_a_z(z_a_cadena(z, 5)) == z
    # Qiskit: qubit 0 a la derecha. z = 1 => solo el qubit 0 en 1.
    assert cadena_qiskit_a_z("00001") == 1
    assert z_a_cadena(1, 5) == "10000"


def test_escalas_anidadas_y_conexas(raiz):
    casos = {e: json.loads((raiz / "data" / f"caso_{e}_{n}.json").read_text()) for e, n in ESCALAS.items()}
    ids = {e: [nd["id"] for nd in c["nodos"]] for e, c in casos.items()}
    assert ids["release"][:10] == ids["demo"] and ids["demo"][:5] == ids["ci"]
    def mapa(c):
        return {(a["u"], a["v"]): a["peso"] for a in c["aristas"]}
    # Toda arista de la escala menor existe en la mayor con el mismo peso.
    for menor, mayor in (("ci", "demo"), ("demo", "release")):
        assert mapa(casos[menor]).items() <= mapa(casos[mayor]).items()
    for c in casos.values():
        assert all(a["distancia_m"] <= c["modelo"]["radio_coordinacion_m"] for a in c["aristas"])
        assert len(mapa(c)) == c["num_aristas"]


def test_pesos_siguen_el_modelo_log_distancia():
    """w = min(1, (250/d)^3) redondeado a 3 decimales (ADR-0002)."""
    import json as _j

    from hqdevops.caso import ruta_caso
    d = _j.loads(ruta_caso("release").read_text())
    for a in d["aristas"]:
        # distancia_m está redondeada a 0,1 m, así que se admite el error que eso induce.
        esperado = min(1.0, (250.0 / a["distancia_m"]) ** 3)
        assert abs(a["peso"] - esperado) <= 5e-4 + 3 * esperado * 0.05 / a["distancia_m"]


def test_cinco_nodos_enumeracion_manual():
    """Oráculo trivial: enumeración con itertools, sin NumPy ni el JSON."""
    caso = cargar_caso("ci")
    mejor = max(sum(w for u, v, w in caso.aristas if bits[u] != bits[v])
                for bits in itertools.product((0, 1), repeat=5))
    assert mejor == pytest.approx(0.796)
