"""Backends y ejecución (muestreo) con el Sampler V2 de qiskit-ibm-runtime.

Fase del cap. 4: 4.3.4.7 Ejecución. ADR-0003 (qué backend en cada evento) y
ADR-0006 (en hardware solo se muestrea con parámetros ya optimizados).

El mismo ``SamplerV2`` se usa para los tres tipos de backend: simulador ideal
(Aer), simulador con ruido (FakeBackend, modo local de qiskit-ibm-runtime) y
hardware real. Así el código de ejecución que se prueba en cada commit es el
mismo que corre en el release.

Credenciales: solo desde las variables de entorno IBM_QUANTUM_TOKEN e
IBM_QUANTUM_INSTANCE (secrets de GitHub). Nunca se registran.
"""
from __future__ import annotations

import os
import time

from qiskit import QuantumCircuit

FAKES = {
    "fake_fez": "FakeFez",
    "fake_kingston": "FakeKingston",
    "fake_marrakesh": "FakeMarrakesh",
}
CANAL_IBM_POR_DEFECTO = "ibm_quantum_platform"


class FaltanCredenciales(RuntimeError):
    pass


def backend_local(nombre: str):
    if nombre == "aer_ideal":
        from qiskit_aer import AerSimulator
        return AerSimulator()
    if nombre in FAKES:
        from qiskit_ibm_runtime import fake_provider
        return getattr(fake_provider, FAKES[nombre])()
    raise ValueError(f"Backend local desconocido: {nombre}")


def hay_credenciales_ibm() -> bool:
    return bool(os.environ.get("IBM_QUANTUM_TOKEN") and os.environ.get("IBM_QUANTUM_INSTANCE"))


def servicio_ibm():
    if not hay_credenciales_ibm():
        raise FaltanCredenciales("Definir IBM_QUANTUM_TOKEN e IBM_QUANTUM_INSTANCE")
    from qiskit_ibm_runtime import QiskitRuntimeService
    return QiskitRuntimeService(
        channel=os.environ.get("IBM_QUANTUM_CHANNEL", CANAL_IBM_POR_DEFECTO),
        token=os.environ["IBM_QUANTUM_TOKEN"],
        instance=os.environ["IBM_QUANTUM_INSTANCE"],
    )


def backends_ibm(nombres) -> tuple[list, dict]:
    """Backends reales y su cola actual (trabajos pendientes)."""
    srv = servicio_ibm()
    bks, colas = [], {}
    for n in nombres:
        b = srv.backend(n)
        bks.append(b)
        try:
            colas[n] = int(b.status().pending_jobs)
        except Exception:  # noqa: BLE001 - la cola es solo un desempate
            colas[n] = None
    return bks, colas


def es_real(backend) -> bool:
    return backend.name.startswith("ibm_")


def muestrear(tc: QuantumCircuit, backend, shots: int, semilla: int,
              etiquetas: list[str] | None = None) -> dict:
    """Ejecuta un circuito ya transpilado y devuelve conteos y metadatos."""
    from qiskit_ibm_runtime import SamplerV2

    sampler = SamplerV2(mode=backend)
    sampler.options.default_shots = shots
    if es_real(backend):
        if etiquetas:
            sampler.options.environment.job_tags = etiquetas
    else:
        sampler.options.simulator.seed_simulator = semilla
    t0 = time.perf_counter()
    job = sampler.run([tc])
    res = job.result()
    dur = time.perf_counter() - t0
    datos = res[0].data
    registro = "meas" if hasattr(datos, "meas") else next(iter(datos.keys()))
    conteos = getattr(datos, registro).get_counts()
    meta = {
        "backend": backend.name,
        "shots": shots,
        "semilla_simulador": None if es_real(backend) else semilla,
        "duracion_pared_s": round(dur, 3),
        "job_id": job.job_id() if es_real(backend) else None,
        "uso_qpu_s": None,
    }
    if es_real(backend):
        try:
            meta["uso_qpu_s"] = job.metrics().get("usage", {}).get("quantum_seconds")
        except Exception:  # noqa: BLE001
            pass
    return {"conteos": conteos, "meta": meta}
