"""Transpilación, métricas estructurales y deriva respecto de una línea base.

Fases del cap. 4: 4.3.4.6 Optimización y compilación; 4.3.5.5 Observabilidad.
ADR-0007 (inspirado en Peltonen et al., 2026).
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

from qiskit import QuantumCircuit
from qiskit.transpiler import generate_preset_pass_manager

from .caso import RAIZ

RUTA_LINEA_BASE = RAIZ / "baselines" / "transpilacion.json"
NIVEL_OPTIMIZACION = 3
SEMILLAS_TRANSPILADOR = (11, 23, 37, 41, 53)   # k = 5 semillas fijas (ADR-0004)
UMBRAL_ADVERTENCIA = 0.10                      # +10 % (ADR-0007)
UMBRAL_FALLO = 0.25                            # +25 % (ADR-0007)
METRICAS_VIGILADAS = ("profundidad", "profundidad_2q", "compuertas_2q")
_NO_FISICAS = {"barrier", "delay"}


@dataclass
class Metricas:
    ancho: int
    qubits_fisicos: list[int]
    profundidad: int
    profundidad_2q: int
    compuertas_2q: int
    compuertas_total: int
    conteo: dict[str, int]
    esp: float | None
    semilla_transpilador: int

    def a_dict(self) -> dict:
        return asdict(self)


def transpilar(qc: QuantumCircuit, backend, semilla: int) -> QuantumCircuit:
    pm = generate_preset_pass_manager(optimization_level=NIVEL_OPTIMIZACION,
                                      backend=backend, seed_transpiler=semilla)
    return pm.run(qc)


def qubits_usados(tc: QuantumCircuit) -> list[int]:
    usados = set()
    for ins in tc.data:
        if ins.operation.name in _NO_FISICAS:
            continue
        usados.update(tc.find_bit(q).index for q in ins.qubits)
    return sorted(usados)


def esp(tc: QuantumCircuit, backend) -> float | None:
    """Probabilidad de éxito estimada: Π (1 - error) de cada instrucción física,
    con los errores de la calibración del ``target`` del backend. None si el
    backend no publica errores (simulador ideal)."""
    target = getattr(backend, "target", None)
    if target is None:
        return None
    log_p, alguno = 0.0, False
    for ins in tc.data:
        nombre = ins.operation.name
        if nombre in _NO_FISICAS or nombre not in target.operation_names:
            continue
        qargs = tuple(tc.find_bit(q).index for q in ins.qubits)
        props = target[nombre].get(qargs) if target[nombre] else None
        err = getattr(props, "error", None) if props is not None else None
        if err is None:
            continue
        alguno = True
        log_p += math.log(max(1e-12, 1.0 - err))
    return math.exp(log_p) if alguno else None


def medir(tc: QuantumCircuit, backend, semilla: int) -> Metricas:
    conteo = {k: int(v) for k, v in tc.count_ops().items() if k not in _NO_FISICAS}
    dos_q = sum(1 for ins in tc.data
                if ins.operation.num_qubits == 2 and ins.operation.name not in _NO_FISICAS)
    usados = qubits_usados(tc)
    return Metricas(
        ancho=len(usados),
        qubits_fisicos=usados,
        profundidad=tc.depth(lambda i: i.operation.name not in _NO_FISICAS),
        profundidad_2q=tc.depth(lambda i: i.operation.num_qubits == 2
                                and i.operation.name not in _NO_FISICAS),
        compuertas_2q=dos_q,
        compuertas_total=sum(v for k, v in conteo.items() if k != "measure"),
        conteo=conteo,
        esp=esp(tc, backend),
        semilla_transpilador=semilla,
    )


def mejor_transpilacion(qc: QuantumCircuit, backend,
                        semillas=SEMILLAS_TRANSPILADOR) -> tuple[QuantumCircuit, Metricas, list[dict]]:
    """Transpila con cada semilla y se queda con la de menos compuertas 2q
    (desempate: menor profundidad, luego mayor ESP). Devuelve también todas las
    pruebas para la evidencia."""
    pruebas = []
    for s in semillas:
        tc = transpilar(qc, backend, s)
        pruebas.append((tc, medir(tc, backend, s)))
    pruebas.sort(key=lambda t: (t[1].compuertas_2q, t[1].profundidad, -(t[1].esp or 0)))
    tc, m = pruebas[0]
    resumen = [{"semilla": mm.semilla_transpilador, "compuertas_2q": mm.compuertas_2q,
                "profundidad": mm.profundidad, "esp": mm.esp} for _, mm in pruebas]
    return tc, m, resumen


# ---------------------------------------------------------------------------
# Deriva (ADR-0007)
# ---------------------------------------------------------------------------
def clave(escala: str, backend_nombre: str) -> str:
    return f"{escala}|{backend_nombre}"


def cargar_linea_base(ruta: Path = RUTA_LINEA_BASE) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {"entradas": {}}


def evaluar_deriva(m: Metricas, escala: str, backend_nombre: str,
                   linea_base: dict | None = None) -> dict:
    lb = (linea_base or cargar_linea_base())["entradas"].get(clave(escala, backend_nombre))
    if lb is None:
        return {"veredicto": "sin_linea_base", "variaciones": {}, "linea_base": None}
    variaciones = {}
    for k in METRICAS_VIGILADAS:
        base = lb[k]
        variaciones[k] = 0.0 if base == 0 else round((getattr(m, k) - base) / base, 4)
    peor = max(variaciones.values())
    if peor > UMBRAL_FALLO:
        veredicto = "falla"
    elif peor > UMBRAL_ADVERTENCIA:
        veredicto = "advierte"
    else:
        veredicto = "pasa"
    return {"veredicto": veredicto, "peor_variacion": peor, "variaciones": variaciones,
            "umbrales": {"advertencia": UMBRAL_ADVERTENCIA, "fallo": UMBRAL_FALLO},
            "linea_base": lb}
