"""Lectura de casos, evidencias y trazabilidad. Lo usan la API y el generador del panel estático."""
from __future__ import annotations

import json
import os
from pathlib import Path

from hqdevops import flujo
from hqdevops.caso import ESCALAS, RAIZ, ruta_caso

DIR_EVIDENCIAS = Path(os.environ.get("HQ_EVIDENCIAS", RAIZ / "evidencias"))
RUTA_LINEA_BASE = RAIZ / "baselines" / "transpilacion.json"
DIR_MONITOREO = RAIZ / "monitoreo"


def casos() -> list[dict]:
    salida = []
    for e, n in ESCALAS.items():
        d = json.loads(ruta_caso(e).read_text(encoding="utf-8"))
        salida.append({"escala": e, "num_nodos": n, "num_aristas": d["num_aristas"],
                       "corte_maximo": d["referencia_clasica"]["corte_maximo"]})
    return salida


def caso(escala: str) -> dict:
    return json.loads(ruta_caso(escala).read_text(encoding="utf-8"))


def _evidencias_en_disco() -> list[Path]:
    if not DIR_EVIDENCIAS.exists():
        return []
    return sorted(DIR_EVIDENCIAS.rglob("*.json"))


def evidencia(eid: str) -> dict | None:
    for p in _evidencias_en_disco():
        if p.stem == eid:
            return json.loads(p.read_text(encoding="utf-8"))
    return None


def resumen_evidencia(d: dict) -> dict:
    r = d["resultados"]
    mit = r.get("mitigado_prob") or r.get("mitigado")
    return {
        "id": d["id"], "fecha_utc": d["fecha_utc"], "escala": d["escala"], "modo": d["modo"],
        "backend": d["backend_ejecucion"], "seleccionado": d.get("backend_seleccionado"),
        "sha": (d["git"].get("sha") or "")[:7], "run_url": d["git"].get("run_url"),
        "ratio_ideal": r["ideal_exacto"]["ratio_esperado"],
        "ratio_sin_mitigar": r["sin_mitigar"]["ratio_esperado"],
        "ratio_mitigado": mit["ratio_esperado"] if mit else None,
        "mejor_ratio": r["sin_mitigar"]["mejor_ratio"],
        "mejor_es_optimo": r["sin_mitigar"]["mejor_es_optimo"],
        "aprobado": d["puertas_calidad"]["aprobado"],
    }


def evidencias() -> list[dict]:
    salida = []
    for p in _evidencias_en_disco():
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            salida.append(resumen_evidencia(d))
        except (KeyError, json.JSONDecodeError):
            continue
    return sorted(salida, key=lambda x: x["fecha_utc"], reverse=True)


def ultima_evidencia(escala: str) -> dict | None:
    for s in evidencias():
        if s["escala"] == escala:
            return evidencia(s["id"])
    return None


def resultados() -> list[dict]:
    """Última ejecución por (escala, backend)."""
    vistos, tabla = set(), []
    for s in evidencias():
        k = (s["escala"], s["backend"])
        if k not in vistos:
            vistos.add(k)
            tabla.append(s)
    orden = {"ci": 0, "demo": 1, "release": 2}
    return sorted(tabla, key=lambda s: (orden[s["escala"]], s["backend"]))


def trazabilidad() -> list[dict]:
    return [{"id": eid, "nombre": n, "tipo": t, "fase_cap4": f, "adr": a}
            for eid, (n, t, f, a) in flujo.ETAPAS.items()]


def linea_base() -> dict:
    return json.loads(RUTA_LINEA_BASE.read_text(encoding="utf-8")) if RUTA_LINEA_BASE.exists() else {}


def monitoreo() -> list[dict]:
    if not DIR_MONITOREO.exists():
        return []
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(DIR_MONITOREO.glob("*.json"))]
