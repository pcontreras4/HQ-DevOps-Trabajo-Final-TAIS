"""Carga del caso de estudio y funciones clásicas de MaxCut.

Fase del cap. 4: 4.3.2.1 (requisitos: datos del problema) y 4.3.4.4
(enriquecimiento: los pesos del caso definen el hamiltoniano de costo).
ADR-0002.

Convención de bits (en todo el paquete):
  * Un entero ``z`` codifica una asignación: el bit k de ``z`` es el canal del
    nodo k (0 = canal A, 1 = canal B). Es el orden *little-endian* de Qiskit,
    donde el índice de un vector de estado o de una cadena de conteo leída como
    entero en base 2 tiene el qubit 0 en el bit menos significativo.
  * Para mostrar, ``z_a_cadena`` produce una cadena con el nodo 0 a la izquierda
    (el mismo formato que ``soluciones_optimas`` en data/caso_*.json).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
DIR_DATA = RAIZ / "data"

ESCALAS = {"ci": 5, "demo": 10, "release": 18}


@dataclass(frozen=True)
class Caso:
    escala: str
    n: int
    aristas: tuple[tuple[int, int, float], ...]
    nodos: tuple[dict, ...]
    peso_total: float
    corte_maximo: float
    soluciones_optimas: tuple[str, ...]
    sha256: str
    ruta: str
    _cortes: np.ndarray | None = field(default=None, repr=False, compare=False)

    # -- MaxCut ---------------------------------------------------------------
    def corte(self, z: int) -> float:
        """Peso de las aristas cuyos extremos quedan en canales distintos."""
        return float(sum(w for u, v, w in self.aristas if ((z >> u) ^ (z >> v)) & 1))

    def interferencia(self, z: int) -> float:
        """Interferencia total = peso de las aristas con ambos extremos en el mismo canal."""
        return self.peso_total - self.corte(z)

    def vector_cortes(self) -> np.ndarray:
        """C(z) para z = 0 .. 2^n - 1 (vectorizado). Se calcula una vez y se reutiliza."""
        if self._cortes is None:
            z = np.arange(2**self.n, dtype=np.int64)
            c = np.zeros(2**self.n, dtype=np.float64)
            for u, v, w in self.aristas:
                c += w * (((z >> u) ^ (z >> v)) & 1)
            object.__setattr__(self, "_cortes", c)
        return self._cortes  # type: ignore[return-value]

    def fuerza_bruta(self) -> tuple[float, list[int]]:
        """Óptimo exacto por enumeración completa (independiente del JSON)."""
        c = self.vector_cortes()
        mejor = float(c.max())
        return mejor, [int(z) for z in np.flatnonzero(np.isclose(c, mejor, atol=1e-9))]


def z_a_cadena(z: int, n: int) -> str:
    """Entero -> cadena con el nodo 0 a la izquierda."""
    return format(z, f"0{n}b")[::-1]


def cadena_a_z(cadena: str) -> int:
    """Cadena con el nodo 0 a la izquierda -> entero."""
    return int(cadena[::-1], 2)


def cadena_qiskit_a_z(clave: str) -> int:
    """Clave de conteo de Qiskit (qubit 0 a la derecha) -> entero."""
    return int(clave.replace(" ", ""), 2)


def ruta_caso(escala: str) -> Path:
    if escala not in ESCALAS:
        raise ValueError(f"Escala desconocida: {escala!r}. Opciones: {sorted(ESCALAS)}")
    return DIR_DATA / f"caso_{escala}_{ESCALAS[escala]}.json"


def cargar_caso(escala: str) -> Caso:
    ruta = ruta_caso(escala)
    crudo = ruta.read_bytes()
    d = json.loads(crudo)
    ref = d["referencia_clasica"]
    return Caso(
        escala=d["escala"],
        n=d["num_nodos"],
        aristas=tuple((a["u"], a["v"], float(a["peso"])) for a in d["aristas"]),
        nodos=tuple(d["nodos"]),
        peso_total=float(d["peso_total"]),
        corte_maximo=float(ref["corte_maximo"]),
        soluciones_optimas=tuple(ref["soluciones_optimas"]),
        sha256=hashlib.sha256(crudo).hexdigest(),
        ruta=str(ruta.relative_to(RAIZ)),
    )
