"""Mitigación de errores de lectura con M3 (Nation et al., 2021).

Fase del cap. 4: 4.3.4.8 Mitigación de errores. ADR-0005.

La calibración se mide en el mismo backend y sobre los mismos qubits físicos
que usa el circuito transpilado, justo antes de corregir.
"""
from __future__ import annotations

import time

import mthree
from qiskit import QuantumCircuit


def mitigar(conteos: dict[str, int], tc: QuantumCircuit, backend, shots: int) -> dict:
    mapeo = mthree.utils.final_measurement_mapping(tc)
    t0 = time.perf_counter()
    mit = mthree.M3Mitigation(backend)
    mit.cals_from_system(mapeo, shots=shots, async_cal=False)
    t_cal = time.perf_counter() - t0
    cuasi = mit.apply_correction(conteos, mapeo)
    prob = cuasi.nearest_probability_distribution()
    return {
        "cuasi": {k: float(v) for k, v in cuasi.items()},
        "probabilidad": {k: float(v) for k, v in prob.items()},
        "meta": {
            "metodo": f"mthree {mthree.__version__} (M3)",
            "qubits_fisicos": {int(k): int(v) for k, v in mapeo.items()},
            "shots_calibracion": shots,
            "duracion_calibracion_s": round(t_cal, 3),
            "suma_negativos_cuasi": float(sum(v for v in cuasi.values() if v < 0)),
        },
    }
