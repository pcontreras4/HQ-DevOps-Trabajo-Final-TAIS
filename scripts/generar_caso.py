#!/usr/bin/env python3
"""Genera el caso de estudio: asignación de 2 canales a antenas en Miraflores (Lima).

Problema: cada antena recibe el canal A o el canal B. Dos antenas cercanas en el
mismo canal se interfieren. Minimizar la interferencia total entre antenas del
mismo canal equivale a maximizar el peso de las aristas que quedan entre canales
distintos, es decir, MaxCut ponderado (ver docs/adr/0002-modelo-de-interferencia.md).

El script es determinista y solo usa la biblioteca estándar, para que cualquiera
pueda regenerar data/ y comprobar que los archivos versionados no se alteraron:

    python scripts/generar_caso.py --verificar

Modelo (ADR-0002):
  * Distancia: fórmula de haversine sobre las coordenadas WGS84.
  * Arista (i, j) si d_ij <= RADIO_COORDINACION_M.
  * Peso: w_ij = (D_REF_M / d_ij) ** N_PATH_LOSS, recortado a 1.0, redondeado a 3
    decimales. Es la potencia interferente relativa del modelo log-distancia
    (Rappaport, 2002) con exponente urbano N_PATH_LOSS.

Los sitios son SINTÉTICOS: están ubicados junto a lugares públicos conocidos del
distrito para que las distancias sean realistas, pero no corresponden a antenas
reales de ningún operador.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DATA = RAIZ / "data"

# --- Parámetros del modelo (ADR-0002). Cambiarlos exige un ADR nuevo. ---------
RADIO_COORDINACION_M = 700.0   # radio de coordinación entre microceldas urbanas
D_REF_M = 250.0                # distancia de referencia: peso 1.0 a 250 m o menos
N_PATH_LOSS = 3.0              # exponente de pérdida urbano (rango típico 2.7-3.5)
RADIO_TIERRA_M = 6_371_008.8   # radio medio de la Tierra (IUGG)

# --- Escalas (ADR-0003). Subconjuntos anidados: 5 ⊂ 10 ⊂ 18. ------------------
ESCALAS = {
    "ci": 5,        # pruebas de CI, verificables por fuerza bruta en cada commit
    "demo": 10,     # demostración en simulador con ruido (FakeBackend)
    "release": 18,  # solo en tag de release, hardware IBM real
}

# --- Sitios sintéticos (id, referencia cercana, lat, lon) ---------------------
# Orden = orden de inclusión en las escalas (5 ⊂ 10 ⊂ 18). Se eligió para que cada
# prefijo sea un grafo conexo con el radio de coordinación; el generador lo verifica.
SITIOS = [
    ("A01", "Parque Kennedy", -12.1211, -77.0297),
    ("A02", "Av. Ricardo Palma y Av. Arequipa", -12.1185, -77.0318),
    ("A03", "Av. José Larco y Av. Benavides", -12.1262, -77.0290),
    ("A04", "Av. Petit Thouars y Av. Ricardo Palma", -12.1184, -77.0270),
    ("A05", "Calle Berlín", -12.1238, -77.0330),
    ("A06", "Av. Angamos y Av. Arequipa", -12.1132, -77.0302),
    ("A07", "Parque del Amor", -12.1264, -77.0372),
    ("A08", "Malecón Balta", -12.1290, -77.0352),
    ("A09", "Av. Benavides y Av. La Paz", -12.1265, -77.0245),
    ("A10", "Parque Melitón Porras", -12.1302, -77.0262),
    ("A11", "Larcomar", -12.1319, -77.0303),
    ("A12", "Parque Reducto N.° 2", -12.1295, -77.0212),
    ("A13", "Huaca Pucllana", -12.1105, -77.0336),
    ("A14", "Av. Angamos y Paseo de la República", -12.1138, -77.0228),
    ("A15", "Óvalo Gutiérrez", -12.1107, -77.0373),
    ("A16", "Av. Pardo y Av. Comandante Espinar", -12.1153, -77.0384),
    ("A17", "Av. Del Ejército y Av. Pardo", -12.1125, -77.0430),
    ("A18", "Malecón Cisneros (Parque Grau)", -12.1197, -77.0426),
]


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * RADIO_TIERRA_M * math.asin(math.sqrt(a))


def construir_grafo(n: int) -> dict:
    sitios = SITIOS[:n]
    aristas = []
    for (i, a), (j, b) in itertools.combinations(enumerate(sitios), 2):
        d = haversine_m(a[2], a[3], b[2], b[3])
        if d <= RADIO_COORDINACION_M:
            w = round(min(1.0, (D_REF_M / d) ** N_PATH_LOSS), 3)
            aristas.append({"u": i, "v": j, "distancia_m": round(d, 1), "peso": w})
    return {"sitios": sitios, "aristas": aristas}


def corte(bits: int, aristas: list[dict]) -> float:
    return sum(a["peso"] for a in aristas if ((bits >> a["u"]) ^ (bits >> a["v"])) & 1)


def optimo_fuerza_bruta(n: int, aristas: list[dict]) -> tuple[float, list[str]]:
    """Enumera las 2^(n-1) asignaciones (se fija el nodo 0 por simetría A<->B)."""
    mejor, soluciones = -1.0, []
    for bits in range(2 ** (n - 1)):
        c = round(corte(bits, aristas), 6)
        if c > mejor + 1e-9:
            mejor, soluciones = c, [bits]
        elif abs(c - mejor) <= 1e-9:
            soluciones.append(bits)
    # Cadena con el nodo 0 a la izquierda; se añaden las complementarias.
    todas = set()
    for s in soluciones:
        todas.add(format(s, f"0{n}b")[::-1])
        todas.add(format(s ^ (2 ** n - 1), f"0{n}b")[::-1])
    return mejor, sorted(todas)


def es_conexo(n: int, aristas: list[dict]) -> bool:
    ady = {i: set() for i in range(n)}
    for a in aristas:
        ady[a["u"]].add(a["v"])
        ady[a["v"]].add(a["u"])
    vistos, pila = {0}, [0]
    while pila:
        for v in ady[pila.pop()] - vistos:
            vistos.add(v)
            pila.append(v)
    return len(vistos) == n


def generar() -> dict[str, str]:
    """Devuelve {ruta relativa: contenido} de todos los archivos de data/."""
    salida: dict[str, str] = {}

    filas = ["id,referencia,lat,lon"]
    filas += [f'{s[0]},"{s[1]}",{s[2]:.4f},{s[3]:.4f}' for s in SITIOS]
    salida["data/antenas_miraflores.csv"] = "\n".join(filas) + "\n"

    for escala, n in ESCALAS.items():
        g = construir_grafo(n)
        if not es_conexo(n, g["aristas"]):
            raise SystemExit(f"La escala {escala} ({n} nodos) no es conexa: revisar ADR-0002")
        opt, soluciones = optimo_fuerza_bruta(n, g["aristas"])
        peso_total = round(sum(a["peso"] for a in g["aristas"]), 3)
        caso = {
            "escala": escala,
            "num_nodos": n,
            "num_aristas": len(g["aristas"]),
            "modelo": {
                "radio_coordinacion_m": RADIO_COORDINACION_M,
                "d_ref_m": D_REF_M,
                "n_path_loss": N_PATH_LOSS,
                "peso": "min(1, (d_ref/d)^n), 3 decimales",
                "adr": "docs/adr/0002-modelo-de-interferencia.md",
            },
            "nodos": [
                {"indice": i, "id": s[0], "referencia": s[1], "lat": s[2], "lon": s[3]}
                for i, s in enumerate(g["sitios"])
            ],
            "aristas": g["aristas"],
            "peso_total": peso_total,
            "referencia_clasica": {
                "metodo": "fuerza bruta exhaustiva (2^(n-1) asignaciones)",
                "corte_maximo": opt,
                "interferencia_minima": round(peso_total - opt, 3),
                "soluciones_optimas": soluciones,
                "nota_bits": "bit k de la cadena = canal del nodo k (0=A, 1=B); nodo 0 a la izquierda",
            },
        }
        salida[f"data/caso_{escala}_{n}.json"] = json.dumps(caso, ensure_ascii=False, indent=2) + "\n"

    sumas = {ruta: hashlib.sha256(txt.encode()).hexdigest() for ruta, txt in sorted(salida.items())}
    salida["data/SHA256SUMS"] = "".join(f"{h}  {r}\n" for r, h in sumas.items())
    return salida


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--verificar", action="store_true",
                    help="no escribe; falla si data/ difiere de lo que genera el script")
    args = ap.parse_args()

    archivos = generar()
    if args.verificar:
        distintos = [r for r, t in archivos.items()
                     if not (RAIZ / r).exists() or (RAIZ / r).read_text(encoding="utf-8") != t]
        if distintos:
            print("data/ NO coincide con el generador:", *distintos, sep="\n  ")
            return 1
        print(f"OK: {len(archivos)} archivos de data/ reproducidos byte a byte.")
        return 0

    DATA.mkdir(exist_ok=True)
    for ruta, txt in archivos.items():
        (RAIZ / ruta).write_text(txt, encoding="utf-8")
        print("escrito", ruta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
