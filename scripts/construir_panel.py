#!/usr/bin/env python3
"""Exporta el panel como sitio estático (GitHub Pages o artefacto del pipeline).

    python scripts/construir_panel.py --salida sitio [--evidencias evidencias]

Copia panel/ y escribe en sitio/datos/ los mismos JSON que entregaría la API.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True)
    ap.add_argument("--evidencias", default=str(RAIZ / "evidencias"))
    a = ap.parse_args()
    os.environ["HQ_EVIDENCIAS"] = str(Path(a.evidencias).resolve())
    sys.path.insert(0, str(RAIZ))
    from api import datos  # se importa después de fijar HQ_EVIDENCIAS

    sal = Path(a.salida)
    if sal.exists():
        shutil.rmtree(sal)
    shutil.copytree(RAIZ / "panel", sal)
    d = sal / "datos"
    d.mkdir()

    def escribir(nombre, obj):
        (d / nombre).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")

    for e in ("ci", "demo", "release"):
        escribir(f"caso_{e}.json", datos.caso(e))
        ult = datos.ultima_evidencia(e)
        if ult is not None:
            escribir(f"ultima_{e}.json", ult)
    escribir("trazabilidad.json", datos.trazabilidad())
    escribir("resultados.json", datos.resultados())
    escribir("linea_base.json", datos.linea_base())
    escribir("monitoreo.json", datos.monitoreo())
    escribir("indice.json", datos.evidencias())
    (sal / ".nojekyll").write_text("")
    print(f"Panel estático en {sal} ({len(datos.evidencias())} evidencias)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
