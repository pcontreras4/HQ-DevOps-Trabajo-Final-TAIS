"""Integración E1..E9 en la escala CI, política de cuota (ADR-0003) y evidencia (RNF-05, RNF-07)."""
import copy
import json

import jsonschema
import pytest

from hqdevops import evidencia, flujo


def test_flujo_ci_aprueba_todas_las_puertas(evidencia_ci):
    pc = evidencia_ci["puertas_calidad"]
    assert pc["aprobado"], pc
    reqs = {d["requisito"] for d in pc["detalle"]}
    assert {"RNF-01", "RNF-01b", "RNF-01c", "RNF-04"} <= reqs


def test_flujo_tiene_las_nueve_etapas_en_orden(evidencia_ci):
    assert [e["id"] for e in evidencia_ci["etapas"]] == [f"E{i}" for i in range(1, 10)]
    e7 = evidencia_ci["etapas"][6]
    assert e7["estado"] == "omitida" and "ADR-0005" in e7["nota"]


def test_evidencia_valida_contra_esquema(evidencia_ci):
    doc = {k: v for k, v in evidencia_ci.items() if not k.startswith("_")}
    evidencia.validar(doc)
    roto = copy.deepcopy(doc)
    roto["etapas"][0]["fase_cap4"] = ["9.9"]
    with pytest.raises(jsonschema.ValidationError):
        evidencia.validar(roto)


def test_evidencia_guardada_en_disco(evidencia_ci):
    with open(evidencia_ci["_ruta"], encoding="utf-8") as f:
        guardada = json.load(f)
    assert guardada["id"] == evidencia_ci["id"]
    assert guardada["caso"]["sha256"] == evidencia_ci["etapas"][0]["salidas"]["sha256"]


def test_evidencia_rechaza_secretos(evidencia_ci, monkeypatch):
    doc = {k: v for k, v in evidencia_ci.items() if not k.startswith("_")}
    monkeypatch.setenv("IBM_QUANTUM_TOKEN", "valor-secreto-de-prueba-123")
    doc = copy.deepcopy(doc)
    doc["nota"] = "se coló valor-secreto-de-prueba-123"
    with pytest.raises(ValueError, match="IBM_QUANTUM_TOKEN"):
        evidencia.validar(doc)


def test_reproducible_con_la_misma_semilla(evidencia_ci, tmp_path):
    otra = flujo.ejecutar("ci", directorio=tmp_path)
    assert otra["conteos"] == evidencia_ci["conteos"]
    assert otra["parametros"] == evidencia_ci["parametros"]


def test_estimacion_de_cuota_y_topes():
    cuota = flujo.cargar_politicas()["cuota"]
    est = flujo.estimar_qpu_s(4000, 4000, cuota)
    assert est["shots_totales"] == 12000 and est["trabajos"] == 2
    assert est["estimado_s"] == pytest.approx(12000 * 0.001 + 2 * 5)
    assert est["estimado_s"] <= est["tope_s"]


def test_hardware_exige_confirmacion():
    with pytest.raises(flujo.CuotaExcedida, match="confirmación"):
        flujo.ejecutar("release", guardar=False)


def test_hardware_sin_credenciales_falla_antes_de_enviar(monkeypatch):
    monkeypatch.delenv("IBM_QUANTUM_TOKEN", raising=False)
    monkeypatch.delenv("IBM_QUANTUM_INSTANCE", raising=False)
    from hqdevops import ejecucion
    with pytest.raises(ejecucion.FaltanCredenciales):
        flujo.ejecutar("release", guardar=False, confirmar_hardware=True)


def test_politica_bloquea_shots_excesivos(monkeypatch):
    """Simula el release con perfiles Fake renombrados como equipos reales y una
    política que pide más shots que el tope: debe fallar en E6 sin muestrear."""
    from hqdevops import ejecucion
    original = flujo.cargar_politicas()
    pol = copy.deepcopy(original)
    pol["escalas"]["release"]["shots"] = 999_999
    pol["escalas"]["release"]["reinicios"] = 1
    monkeypatch.setattr(flujo, "cargar_politicas", lambda: pol)

    class Renombrado:
        def __init__(self, b):
            self._b = b
        def __getattr__(self, k):
            return getattr(self._b, k)
        @property
        def name(self):
            return self._b.name.replace("fake_", "ibm_")

    def falsos(nombres):
        return [Renombrado(ejecucion.backend_local(n.replace("ibm_", "fake_"))) for n in nombres], {}
    monkeypatch.setattr(ejecucion, "backends_ibm", falsos)
    monkeypatch.setattr(ejecucion, "hay_credenciales_ibm", lambda: True)
    llamado = {"n": 0}
    monkeypatch.setattr(ejecucion, "muestrear", lambda *a, **k: llamado.update(n=1))
    monkeypatch.setattr(flujo.qaoa, "optimizar", lambda caso, **k: _opt_trivial(caso))
    with pytest.raises(flujo.CuotaExcedida, match="cuota"):
        flujo.ejecutar("release", guardar=False, confirmar_hardware=True)
    assert llamado["n"] == 0


def _opt_trivial(caso):
    from hqdevops.qaoa import ResultadoOptimizacion
    return ResultadoOptimizacion(p=1, gammas=[3.8], betas=[0.35], corte_esperado=0.0, ratio_esperado=0.0,
                                 prob_optimo=0.0, evaluaciones=0, reinicios=0, semilla=0, optimizador="-",
                                 duracion_s=0.0, historial_mejor=[])


@pytest.mark.lento
def test_flujo_demo_con_ruido_y_mitigacion(tmp_path):
    doc = flujo.ejecutar("demo", directorio=tmp_path)
    r = doc["resultados"]
    assert doc["modo"] == "ruido" and doc["backend_ejecucion"].startswith("fake_")
    assert r["mitigado"] is not None and r["mitigado_prob"] is not None
    # Con ruido, el AR no supera el ideal más el margen de muestreo.
    assert r["sin_mitigar"]["ratio_esperado"] <= r["ideal_exacto"]["ratio_esperado"] + 0.02
    assert doc["puertas_calidad"]["aprobado"]
