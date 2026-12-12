"""Orquestador del flujo de ejecución híbrida (primera orquestación, ADR-0008).

Fases del cap. 4: 4.3.3.1 Modelado (secuencia explícita de etapas E1..E9),
4.3.3.2 División (cada etapa declara si es clásica, cuántica o híbrida),
4.3.3.3 Refinamiento de TI (cada etapa se enlaza a su backend según
config/politicas.yaml) y 4.3.3.5 Observabilidad (registro de cada etapa).
"""
from __future__ import annotations

import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

import yaml

from . import ejecucion, evaluacion, evidencia, mitigacion, qaoa, selector
from . import transpilacion as tr
from .caso import RAIZ, cargar_caso

RUTA_POLITICAS = RAIZ / "config" / "politicas.yaml"

# Modelo del flujo: id, nombre, tipo, fases del cap. 4, ADR.
ETAPAS = {
    "E1": ("Cargar caso de estudio", "clasico", ["4.3.2.1", "4.3.4.4"], ["ADR-0002"]),
    "E2": ("Construir circuito QAOA independiente del hardware", "clasico", ["4.3.4.2", "4.3.4.4"], ["ADR-0001"]),
    "E3": ("Optimizar parámetros (bucle híbrido en simulador)", "hibrido", ["4.3.4.7", "4.3.2.2"], ["ADR-0006"]),
    "E4": ("Seleccionar backend (NISQ Analyzer)", "clasico", ["4.3.4.5"], ["ADR-0004"]),
    "E5": ("Transpilar y medir deriva", "clasico", ["4.3.4.6", "4.3.5.5"], ["ADR-0007"]),
    "E6": ("Ejecutar (muestrear)", "cuantico", ["4.3.4.7", "4.3.5.3"], ["ADR-0003", "ADR-0006"]),
    "E7": ("Mitigar errores de lectura (M3)", "hibrido", ["4.3.4.8"], ["ADR-0005"]),
    "E8": ("Evaluar resultados y puertas de calidad", "clasico", ["4.3.4.3", "4.3.2.8"], ["ADR-0001"]),
    "E9": ("Registrar evidencia", "clasico", ["4.3.2.7", "4.3.3.5"], ["ADR-0008"]),
}


class CuotaExcedida(RuntimeError):
    pass


def cargar_politicas(ruta: Path = RUTA_POLITICAS) -> dict:
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


def estimar_qpu_s(shots_qaoa: int, shots_cal: int, cuota: dict) -> dict:
    """Estimación conservadora del uso de QPU (ADR-0003). M3 'balanced' usa en
    total unas 2 × shots de calibración."""
    shots_totales = shots_qaoa + 2 * shots_cal
    trabajos = 2
    est = shots_totales * cuota["segundos_por_shot"] + trabajos * cuota["sobrecosto_por_trabajo_s"]
    return {"shots_totales": shots_totales, "trabajos": trabajos, "estimado_s": round(est, 2),
            "tope_s": cuota["tope_qpu_s_por_release"],
            "max_trabajos": cuota["max_trabajos_qpu_por_release"]}


class Registro:
    def __init__(self):
        self.etapas: list[dict] = []

    @contextmanager
    def etapa(self, eid: str, entradas: dict | None = None):
        nombre, tipo, fases, adr = ETAPAS[eid]
        e = {"id": eid, "nombre": nombre, "tipo": tipo, "fase_cap4": fases, "adr": adr,
             "entradas": entradas or {}, "salidas": {}, "estado": "ok", "nota": None}
        t0 = time.perf_counter()
        try:
            yield e
        except Exception as exc:
            e["estado"], e["nota"] = "error", f"{type(exc).__name__}: {exc}"
            raise
        finally:
            e["duracion_s"] = round(time.perf_counter() - t0, 3)
            self.etapas.append(e)

    def omitir(self, eid: str, motivo: str):
        nombre, tipo, fases, adr = ETAPAS[eid]
        self.etapas.append({"id": eid, "nombre": nombre, "tipo": tipo, "fase_cap4": fases,
                            "adr": adr, "entradas": {}, "salidas": {}, "estado": "omitida",
                            "nota": motivo, "duracion_s": 0.0})


def ejecutar(escala: str, guardar: bool = True, directorio: Path | None = None,
             confirmar_hardware: bool = False, simular_hardware: bool = False) -> dict:
    """Ejecuta E1..E9. ``simular_hardware`` (solo escala release) reemplaza los
    equipos IBM por sus perfiles FakeBackend: ensayo general sin gastar cuota."""
    pol = cargar_politicas()
    cfg = dict(pol["escalas"][escala])
    if simular_hardware and cfg["modo"] == "hardware":
        cfg["modo"] = "ruido"
        cfg["candidatos"] = [c.replace("ibm_", "fake_") for c in cfg["candidatos"]]
    modo = cfg["modo"]
    semilla = int(cfg["semilla"])
    if modo == "hardware":
        # Se valida antes de gastar cómputo: confirmación explícita y credenciales (ADR-0003).
        if not confirmar_hardware:
            raise CuotaExcedida("Modo hardware requiere confirmación explícita (--confirmar-hardware)")
        if not ejecucion.hay_credenciales_ibm():
            raise ejecucion.FaltanCredenciales("Definir IBM_QUANTUM_TOKEN e IBM_QUANTUM_INSTANCE")
    reg = Registro()
    t_inicio = datetime.now(UTC)

    with reg.etapa("E1", {"escala": escala}) as e:
        caso = cargar_caso(escala)
        e["salidas"] = {"ruta": caso.ruta, "sha256": caso.sha256, "n": caso.n,
                        "aristas": len(caso.aristas), "peso_total": caso.peso_total,
                        "corte_maximo": caso.corte_maximo}

    with reg.etapa("E2", {"p": cfg["p"]}) as e:
        circuito = qaoa.construir_circuito(caso, p=cfg["p"])
        e["salidas"] = {"qubits": circuito.num_qubits, "profundidad_logica": circuito.depth(),
                        "conteo_logico": {k: int(v) for k, v in circuito.count_ops().items()},
                        "parametros": [str(x) for x in circuito.parameters]}

    with reg.etapa("E3", {"reinicios": cfg["reinicios"], "semilla": semilla}) as e:
        opt = qaoa.optimizar(caso, p=cfg["p"], reinicios=cfg["reinicios"], semilla=semilla)
        e["salidas"] = opt.a_dict()
        enlazado = qaoa.asignar(circuito, opt.gammas, opt.betas)
        probs_exactas = qaoa.probabilidades_exactas(caso, opt.gammas, opt.betas)

    with reg.etapa("E4", {"candidatos": cfg["candidatos"]}) as e:
        if modo == "hardware":
            backends, colas = ejecucion.backends_ibm(cfg["candidatos"])
        else:
            backends = [ejecucion.backend_local(n) for n in cfg["candidatos"]]
            colas = {}
        sel = selector.seleccionar(enlazado, backends, colas)
        e["salidas"] = selector.publico(sel)
        ganador = sel["_ganador"]
        backend_sel = next(b for b in backends if b.name == sel["ganador"])

    with reg.etapa("E5", {"backend": sel["ganador"], "nivel_optimizacion": tr.NIVEL_OPTIMIZACION}) as e:
        m = ganador["_metricas"]
        deriva = tr.evaluar_deriva(m, escala, sel["ganador"])
        e["salidas"] = {"metricas": m.a_dict(), "deriva": deriva}
        if deriva["veredicto"] == "advierte":
            e["estado"] = "advertencia"

    with reg.etapa("E6", {"modo": modo, "shots": cfg["shots"]}) as e:
        if cfg["ejecutar_en"] == "aer_ideal":
            backend_ej = ejecucion.backend_local("aer_ideal")
            tc_ej = tr.transpilar(enlazado, backend_ej, tr.SEMILLAS_TRANSPILADOR[0])
        else:
            backend_ej, tc_ej = backend_sel, ganador["_transpilado"]
        if modo == "hardware":
            cuota = pol["cuota"]
            est = estimar_qpu_s(cfg["shots"], cfg["shots"], cuota)
            e["entradas"]["estimacion_qpu"] = est
            if cfg["shots"] > cuota["max_shots_por_circuito"] or est["estimado_s"] > est["tope_s"] \
                    or est["trabajos"] > est["max_trabajos"]:
                raise CuotaExcedida(f"La política de cuota impide ejecutar: {est}")
        res = ejecucion.muestrear(tc_ej, backend_ej, cfg["shots"], semilla,
                                  etiquetas=["hq-devops", escala])
        e["salidas"] = {"meta": res["meta"], "conteos_distintos": len(res["conteos"])}
        conteos = res["conteos"]

    mit = None
    if modo == "ideal":
        reg.omitir("E7", "Simulador ideal: no hay error de lectura que mitigar (ADR-0005)")
    else:
        with reg.etapa("E7", {"backend": backend_ej.name, "shots_calibracion": cfg["shots"]}) as e:
            mit = mitigacion.mitigar(conteos, tc_ej, backend_ej, cfg["shots"])
            e["salidas"] = mit["meta"]

    with reg.etapa("E8") as e:
        resultados = {
            "ideal_exacto": {"ratio_esperado": round(opt.ratio_esperado, 6),
                             "prob_optimo": round(opt.prob_optimo, 6)},
            "sin_mitigar": evaluacion.resumen(caso, conteos),
            "mitigado": evaluacion.resumen(caso, mit["cuasi"]) if mit else None,
            "mitigado_prob": evaluacion.resumen(caso, mit["probabilidad"]) if mit else None,
        }
        resultados["sin_mitigar"]["fidelidad_hellinger"] = evaluacion.fidelidad_hellinger(conteos, probs_exactas)
        if mit:
            resultados["mitigado_prob"]["fidelidad_hellinger"] = evaluacion.fidelidad_hellinger(
                mit["probabilidad"], probs_exactas)
        puertas = pol["puertas_calidad"].get(escala, {})
        detalle = []
        if modo == "ideal":
            chi = evaluacion.prueba_chi2(conteos, probs_exactas, puertas.get("chi2_alfa", 0.01))
            resultados["chi2"] = chi
            detalle.append({"requisito": "RNF-01b", "regla": f"χ² no rechaza H0 (α={chi['alfa']})",
                            "valor": chi["p_valor"], "aprobado": not chi["rechaza_h0"]})
        if puertas.get("mejor_es_optimo"):
            detalle.append({"requisito": "RNF-01", "regla": "mejor asignación muestreada = óptimo exacto",
                            "valor": resultados["sin_mitigar"]["mejor_asignacion"],
                            "aprobado": resultados["sin_mitigar"]["mejor_es_optimo"]})
        if puertas.get("ratio_esperado_min") is not None:
            v = resultados["sin_mitigar"]["ratio_esperado"]
            detalle.append({"requisito": "RNF-01c", "regla": f"AR esperado ≥ {puertas['ratio_esperado_min']}",
                            "valor": v, "aprobado": v >= puertas["ratio_esperado_min"]})
        detalle.append({"requisito": "RNF-04", "regla": "deriva de transpilación ≤ +25 %",
                        "valor": deriva.get("peor_variacion"),
                        "aprobado": deriva["veredicto"] != "falla"})
        aprobado = all(d["aprobado"] for d in detalle)
        e["salidas"] = {"aprobado": aprobado, "puertas": len(detalle)}
        if not aprobado:
            e["estado"] = "error"

    ev_id = f"{t_inicio.strftime('%Y%m%dT%H%M%SZ')}_{escala}_{backend_ej.name}"
    with reg.etapa("E9") as e:
        e["salidas"] = {"id": ev_id}
    doc = {
        "id": ev_id,
        "fecha_utc": t_inicio.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "escala": escala,
        "modo": modo,
        "backend_ejecucion": backend_ej.name,
        "backend_seleccionado": sel["ganador"],
        "git": evidencia.info_git(),
        "versiones": evidencia.versiones(),
        "semillas": {"optimizador": semilla, "simulador": None if modo == "hardware" else semilla,
                     "transpilador": ganador["semilla_elegida"]},
        "politica": {"archivo": "config/politicas.yaml", "escala": cfg},
        "caso": {"ruta": caso.ruta, "sha256": caso.sha256, "n": caso.n,
                 "corte_maximo": caso.corte_maximo, "peso_total": caso.peso_total,
                 "soluciones_optimas": list(caso.soluciones_optimas)},
        "parametros": {"p": opt.p, "gammas": opt.gammas, "betas": opt.betas},
        "etapas": reg.etapas,
        "resultados": resultados,
        "conteos": conteos,
        "puertas_calidad": {"aprobado": aprobado, "detalle": detalle},
    }
    if guardar:
        doc["_ruta"] = str(evidencia.guardar(doc, directorio or evidencia.DIR_EVIDENCIAS))
    else:
        evidencia.validar(doc)
    return doc
