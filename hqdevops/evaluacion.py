"""Evaluación de resultados: approximation ratio, mejor solución y prueba χ².

Fases del cap. 4: 4.3.4.3 Pruebas y verificación (aserción estadística) y
4.3.2.8 Análisis.
"""
from __future__ import annotations

import numpy as np
from scipy import stats

from .caso import Caso, cadena_qiskit_a_z, z_a_cadena

MIN_ESPERADO_CHI2 = 5.0


def a_distribucion(datos: dict[str, float]) -> dict[int, float]:
    """Claves de Qiskit -> {z: peso normalizado}. Acepta conteos o cuasi-probabilidades."""
    total = sum(datos.values())
    return {cadena_qiskit_a_z(k): v / total for k, v in datos.items()}


def resumen(caso: Caso, datos: dict[str, float]) -> dict:
    """Métricas de una distribución (conteos, cuasi o probabilidades)."""
    dist = a_distribucion(datos)
    _, optimos = caso.fuerza_bruta()
    esperado = sum(p * caso.corte(z) for z, p in dist.items())
    # Mejor asignación entre las observadas con peso positivo.
    observadas = [z for z, p in dist.items() if p > 0]
    mejor = max(observadas, key=lambda z: (caso.corte(z), dist[z]))
    return {
        "corte_esperado": round(esperado, 6),
        "ratio_esperado": round(esperado / caso.corte_maximo, 6),
        "prob_optimo": round(sum(dist.get(z, 0.0) for z in optimos), 6),
        "mejor_asignacion": z_a_cadena(mejor, caso.n),
        "mejor_corte": round(caso.corte(mejor), 6),
        "mejor_interferencia": round(caso.interferencia(mejor), 6),
        "mejor_ratio": round(caso.corte(mejor) / caso.corte_maximo, 6),
        "mejor_es_optimo": mejor in optimos,
        "asignaciones_distintas": len(observadas),
    }


def prueba_chi2(conteos: dict[str, int], probs_exactas: np.ndarray,
                alfa: float = 0.01) -> dict:
    """Bondad de ajuste de los conteos frente a las probabilidades exactas del
    vector de estado. Las celdas con frecuencia esperada < 5 se agrupan en una
    sola celda (regla de Cochran) para que la aproximación χ² sea válida."""
    shots = sum(conteos.values())
    obs = np.zeros_like(probs_exactas)
    for k, v in conteos.items():
        obs[cadena_qiskit_a_z(k)] += v
    esp = probs_exactas * shots
    grandes = esp >= MIN_ESPERADO_CHI2
    o = list(obs[grandes])
    e = list(esp[grandes])
    if (~grandes).any():
        o.append(obs[~grandes].sum())
        e.append(esp[~grandes].sum())
    o, e = np.array(o), np.array(e)
    e = e * (o.sum() / e.sum())  # corrige redondeo numérico
    estad, pval = stats.chisquare(o, e)
    return {
        "estadistico": round(float(estad), 4),
        "gl": int(len(o) - 1),
        "p_valor": round(float(pval), 6),
        "alfa": alfa,
        "celdas": int(len(o)),
        "celdas_agrupadas": int((~grandes).sum()),
        "rechaza_h0": bool(pval < alfa),
        "h0": "los conteos provienen de la distribución exacta del circuito",
    }


def fidelidad_hellinger(datos: dict[str, float], probs_exactas: np.ndarray) -> float:
    """Fidelidad de Hellinger entre una distribución medida y la exacta."""
    dist = a_distribucion({k: max(0.0, v) for k, v in datos.items()})
    bc = sum(np.sqrt(p * probs_exactas[z]) for z, p in dist.items())
    return round(float(bc**2), 6)
