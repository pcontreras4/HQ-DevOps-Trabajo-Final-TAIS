"""Circuito QAOA y optimización de parámetros.

Fases del cap. 4:
  * 4.3.4.2 Implementación independiente del hardware: ``construir_circuito`` no
    referencia ningún equipo; solo usa H, RZZ y RX.
  * 4.3.4.4 Enriquecimiento: los pesos del caso entran como ángulos de RZZ.
  * 4.3.4.7 Ejecución (bucle híbrido): ``optimizar`` alterna la evaluación del
    estado cuántico (simulada de forma exacta) con COBYLA. ADR-0006.

Hamiltoniano de costo: C = Σ_(i,j) w_ij (1 - Z_i Z_j) / 2, de modo que
C|z> = corte(z)|z>. Capa de costo: exp(-iγC) = fase global · Π exp(+iγ w_ij Z_i Z_j / 2)
= Π RZZ(-γ w_ij). Capa de mezcla: exp(-iβ Σ X_k) = Π RX(2β).

El simulador exacto de este módulo (``estado_qaoa``) está escrito en NumPy, sin
Qiskit, para poder contrastarlo con ``qiskit.quantum_info.Statevector`` en las
pruebas: dos implementaciones independientes deben coincidir (4.3.4.3).
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from scipy.optimize import minimize

from .caso import Caso


# ---------------------------------------------------------------------------
# Circuito (independiente del hardware)
# ---------------------------------------------------------------------------
def construir_circuito(caso: Caso, p: int = 1, medir: bool = True) -> QuantumCircuit:
    """Circuito QAOA de profundidad p con parámetros simbólicos γ[0..p-1], β[0..p-1]."""
    gamma = ParameterVector("γ", p)
    beta = ParameterVector("β", p)
    qc = QuantumCircuit(caso.n, name=f"qaoa_{caso.escala}_p{p}")
    qc.h(range(caso.n))
    for capa in range(p):
        for u, v, w in caso.aristas:
            qc.rzz(-gamma[capa] * w, u, v)
        for k in range(caso.n):
            qc.rx(2 * beta[capa], k)
    if medir:
        qc.measure_all()
    return qc


def asignar(qc: QuantumCircuit, gammas, betas) -> QuantumCircuit:
    """Sustituye γ y β por valores numéricos."""
    valores = {}
    for prm in qc.parameters:
        nombre, idx = prm.vector.name, prm.index
        valores[prm] = float(gammas[idx] if nombre == "γ" else betas[idx])
    return qc.assign_parameters(valores)


# ---------------------------------------------------------------------------
# Simulación exacta en NumPy (independiente de Qiskit)
# ---------------------------------------------------------------------------
def _aplicar_rx(psi: np.ndarray, n: int, beta: float) -> np.ndarray:
    """Aplica RX(2β) a cada qubit. Para el qubit k se ve el vector como
    (2^(n-k-1), 2, 2^k): el eje central es el bit k del índice."""
    c, s = np.cos(beta), -1j * np.sin(beta)
    psi = psi.copy()
    for k in range(n):
        t = psi.reshape(2 ** (n - k - 1), 2, 2**k)
        a0 = t[:, 0, :].copy()
        a1 = t[:, 1, :]
        t[:, 0, :] = c * a0 + s * a1
        t[:, 1, :] = s * a0 + c * a1
    return psi


def estado_qaoa(caso: Caso, gammas, betas) -> np.ndarray:
    """Vector de estado exacto (índice z, qubit k = bit k de z)."""
    n = caso.n
    cortes = caso.vector_cortes()
    psi = np.full(2**n, 2 ** (-n / 2), dtype=np.complex128)
    for g, b in zip(gammas, betas, strict=True):
        psi = psi * np.exp(-1j * g * cortes)
        psi = _aplicar_rx(psi, n, b)
    return psi


def probabilidades_exactas(caso: Caso, gammas, betas) -> np.ndarray:
    return np.abs(estado_qaoa(caso, gammas, betas)) ** 2


def corte_esperado(caso: Caso, gammas, betas) -> float:
    return float(probabilidades_exactas(caso, gammas, betas) @ caso.vector_cortes())


# ---------------------------------------------------------------------------
# Optimización clásica (ADR-0006)
# ---------------------------------------------------------------------------
@dataclass
class ResultadoOptimizacion:
    p: int
    gammas: list[float]
    betas: list[float]
    corte_esperado: float
    ratio_esperado: float
    prob_optimo: float
    evaluaciones: int
    reinicios: int
    semilla: int
    optimizador: str
    duracion_s: float
    historial_mejor: list[float]

    def a_dict(self) -> dict:
        return asdict(self)


def optimizar(caso: Caso, p: int = 1, reinicios: int = 10, semilla: int = 2026,
              maxiter: int = 200, inicial: tuple[list[float], list[float]] | None = None
              ) -> ResultadoOptimizacion:
    """Maximiza ⟨C⟩ con COBYLA acotado, desde varios puntos iniciales reproducibles.

    Dominio: γ ∈ [0, π / w_min] y β ∈ [0, π/2]. β tiene período π/2 en ⟨C⟩ para
    MaxCut (la simetría global X^n del problema), así que [0, π/2] cubre todo el
    rango sin duplicar soluciones. Para γ no hay período exacto con pesos reales;
    la cota π / w_min cubre la zona donde todas las aristas giran como máximo π.

    ``inicial`` (opcional) agrega como primer punto de partida una solución de
    p - 1 capas extendida por interpolación lineal (estrategia INTERP de
    Zhou et al., 2020), lo que evita que p = 2 quede peor que p = 1.
    """
    rng = np.random.default_rng(semilla)
    w_min = float(min(w for _, _, w in caso.aristas))
    cota_gamma = float(np.pi / w_min)
    cotas = [(0.0, cota_gamma)] * p + [(0.0, np.pi / 2)] * p
    t0 = time.perf_counter()
    evaluaciones = 0
    mejor_x, mejor_val, historial = None, -np.inf, []

    def objetivo(x):
        nonlocal evaluaciones
        evaluaciones += 1
        return -corte_esperado(caso, x[:p], x[p:])

    puntos = []
    if p == 1 and inicial is None:
        puntos.extend(_semillas_rejilla(caso, cota_gamma, reinicios))
        evaluaciones += GRID_GAMMA * GRID_BETA
    if inicial is not None:
        puntos.append(np.concatenate([_interp(inicial[0], p), _interp(inicial[1], p)]))
    while len(puntos) < reinicios:
        puntos.append(np.concatenate([rng.uniform(0, cota_gamma, p),
                                      rng.uniform(0, np.pi / 2, p)]))

    for x0 in puntos:
        res = minimize(objetivo, np.clip(x0, [c[0] for c in cotas], [c[1] for c in cotas]),
                       method="COBYLA", bounds=cotas,
                       options={"maxiter": maxiter, "rhobeg": 0.05 * cota_gamma})
        if -res.fun > mejor_val:
            mejor_val, mejor_x = -res.fun, res.x
        historial.append(round(float(mejor_val), 6))

    gammas, betas = mejor_x[:p], mejor_x[p:]
    probs = probabilidades_exactas(caso, gammas, betas)
    _, optimos = caso.fuerza_bruta()
    return ResultadoOptimizacion(
        p=p,
        gammas=[float(g) for g in gammas],
        betas=[float(b) for b in betas],
        corte_esperado=float(mejor_val),
        ratio_esperado=float(mejor_val / caso.corte_maximo),
        prob_optimo=float(probs[optimos].sum()),
        evaluaciones=evaluaciones,
        reinicios=len(puntos),
        semilla=semilla,
        optimizador=f"scipy.optimize.minimize(method='COBYLA', maxiter={maxiter}, bounds)",
        duracion_s=round(time.perf_counter() - t0, 3),
        historial_mejor=historial,
    )


GRID_GAMMA, GRID_BETA = 64, 16


def _semillas_rejilla(caso: Caso, cota_gamma: float, k: int) -> list[np.ndarray]:
    """Para p = 1: evalúa ⟨C⟩ en una rejilla 64 × 16 de (γ, β) y devuelve los k mejores
    máximos locales de la rejilla como puntos de partida. Es determinista y evita
    depender de la suerte del punto inicial en un paisaje con muchos máximos."""
    gs = np.linspace(0, cota_gamma, GRID_GAMMA)
    bs = np.linspace(0, np.pi / 2, GRID_BETA)
    z = np.array([[corte_esperado(caso, [g], [b]) for b in bs] for g in gs])
    maximos = []
    for i in range(GRID_GAMMA):
        for j in range(GRID_BETA):
            vecinos = z[max(0, i - 1):i + 2, max(0, j - 1):j + 2]
            if z[i, j] >= vecinos.max():
                maximos.append((z[i, j], gs[i], bs[j]))
    maximos.sort(reverse=True)
    return [np.array([g, b]) for _, g, b in maximos[:k]]


def _interp(valores: list[float], p: int) -> np.ndarray:
    """Extiende parámetros de p-1 capas a p capas por interpolación lineal (INTERP)."""
    q = len(valores)
    if q == p:
        return np.asarray(valores, dtype=float)
    if q != p - 1:
        raise ValueError("INTERP extiende de p-1 a p capas")
    v = np.concatenate([[0.0], valores, [0.0]])  # v[0] = v[q+1] = 0
    return np.array([((i - 1) / q) * v[i - 1] + ((q - i + 1) / q) * v[i]
                     for i in range(1, p + 1)])
