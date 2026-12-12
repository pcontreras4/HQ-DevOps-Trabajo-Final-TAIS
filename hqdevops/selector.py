"""Selección de backend al estilo NISQ Analyzer (Salm et al., 2020).

Fase del cap. 4: 4.3.4.5 Selección de hardware cuántico. ADR-0004.

Pasos: (1) transpilar el circuito para cada candidato con k semillas; (2) filtrar
por factibilidad: ancho ≤ qubits del equipo y profundidad ≤ d_max, donde
d_max = min(T1, T2) medio de los qubits usados / duración media de la compuerta
de dos qubits en esos qubits; (3) ordenar por ESP, desempate por compuertas 2q y
por trabajos en cola.
"""
from __future__ import annotations

import statistics

from qiskit import QuantumCircuit

from . import transpilacion as tr

CANDIDATOS_FAKE = ("fake_fez", "fake_kingston", "fake_marrakesh")
CANDIDATOS_IBM = ("ibm_fez", "ibm_kingston", "ibm_marrakesh")


def _coherencia_y_duracion(backend, qubits: list[int], tc: QuantumCircuit) -> tuple[float | None, float | None]:
    target = backend.target
    tiempos = []
    for q in qubits:
        props = target.qubit_properties[q] if target.qubit_properties else None
        if props is None:
            continue
        t1, t2 = getattr(props, "t1", None), getattr(props, "t2", None)
        vals = [t for t in (t1, t2) if t]
        if vals:
            tiempos.append(min(vals))
    duraciones = []
    for ins in tc.data:
        op = ins.operation
        if op.num_qubits != 2 or op.name not in target.operation_names:
            continue
        qargs = tuple(tc.find_bit(q).index for q in ins.qubits)
        props = target[op.name].get(qargs)
        if props is not None and props.duration:
            duraciones.append(props.duration)
    coh = statistics.mean(tiempos) if tiempos else None
    dur = statistics.mean(duraciones) if duraciones else None
    return coh, dur


def evaluar_candidato(qc: QuantumCircuit, backend, cola: int | None = None) -> dict:
    tc, m, pruebas = tr.mejor_transpilacion(qc, backend)
    coh, dur = _coherencia_y_duracion(backend, m.qubits_fisicos, tc)
    d_max = int(coh / dur) if coh and dur else None
    factible_ancho = m.ancho <= backend.num_qubits
    factible_prof = d_max is None or m.profundidad <= d_max
    return {
        "backend": backend.name,
        "num_qubits": backend.num_qubits,
        "ancho": m.ancho,
        "profundidad": m.profundidad,
        "profundidad_2q": m.profundidad_2q,
        "compuertas_2q": m.compuertas_2q,
        "coherencia_media_s": coh,
        "duracion_2q_media_s": dur,
        "d_max": d_max,
        "esp": m.esp,
        "cola": cola,
        "factible": bool(factible_ancho and factible_prof),
        "motivo_descarte": None if factible_ancho and factible_prof else
            ("ancho > qubits" if not factible_ancho else "profundidad > d_max"),
        "semilla_elegida": m.semilla_transpilador,
        "pruebas_semillas": pruebas,
        "_transpilado": tc,
        "_metricas": m,
    }


def seleccionar(qc: QuantumCircuit, backends: list, colas: dict | None = None) -> dict:
    """Devuelve {'ganador': nombre, 'candidatos': [...], 'criterio': texto}."""
    colas = colas or {}
    evals = [evaluar_candidato(qc, b, colas.get(b.name)) for b in backends]
    factibles = [e for e in evals if e["factible"]]
    if not factibles:
        raise RuntimeError("Ningún backend candidato es factible para el circuito")
    factibles.sort(key=lambda e: (-(e["esp"] or 0), e["compuertas_2q"],
                                  e["cola"] if e["cola"] is not None else 0))
    ganador = factibles[0]
    for i, e in enumerate(sorted(evals, key=lambda e: (not e["factible"], -(e["esp"] or 0)))):
        e["rango"] = i + 1
    return {
        "ganador": ganador["backend"],
        "criterio": "factibilidad (ancho, d_max) y luego mayor ESP; desempate: menos 2q, menos cola",
        "candidatos": evals,
        "_ganador": ganador,
    }


def publico(sel: dict) -> dict:
    """Versión serializable (sin circuitos) para la evidencia."""
    return {
        "ganador": sel["ganador"],
        "criterio": sel["criterio"],
        "candidatos": [{k: v for k, v in c.items() if not k.startswith("_")}
                       for c in sel["candidatos"]],
    }
