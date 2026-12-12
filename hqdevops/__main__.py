"""Interfaz de línea de comandos.

    python -m hqdevops ejecutar --escala ci
    python -m hqdevops ejecutar --escala release --confirmar-hardware
    python -m hqdevops linea-base           # regenera baselines/transpilacion.json
    python -m hqdevops deriva --escala demo # solo transpila y compara (sin ejecutar)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import ejecucion, flujo, qaoa
from . import transpilacion as tr
from .caso import cargar_caso
from .evidencia import ahora_utc, versiones


def _circuito_optimo(escala: str, pol: dict):
    cfg = pol["escalas"][escala]
    caso = cargar_caso(escala)
    opt = qaoa.optimizar(caso, p=cfg["p"], reinicios=cfg["reinicios"], semilla=int(cfg["semilla"]))
    return qaoa.asignar(qaoa.construir_circuito(caso, p=cfg["p"]), opt.gammas, opt.betas)


def cmd_ejecutar(a) -> int:
    doc = flujo.ejecutar(a.escala, directorio=Path(a.salida) if a.salida else None,
                         confirmar_hardware=a.confirmar_hardware,
                         simular_hardware=a.simular_hardware)
    r = doc["resultados"]
    print(json.dumps({
        "evidencia": doc.get("_ruta"),
        "backend": doc["backend_ejecucion"],
        "seleccionado": doc["backend_seleccionado"],
        "ratio_ideal": r["ideal_exacto"]["ratio_esperado"],
        "ratio_sin_mitigar": r["sin_mitigar"]["ratio_esperado"],
        "ratio_mitigado": r["mitigado"]["ratio_esperado"] if r["mitigado"] else None,
        "mejor_es_optimo": r["sin_mitigar"]["mejor_es_optimo"],
        "puertas": doc["puertas_calidad"],
    }, ensure_ascii=False, indent=2))
    return 0 if doc["puertas_calidad"]["aprobado"] else 1


def cmd_linea_base(a) -> int:
    pol = flujo.cargar_politicas()
    entradas = {}
    for escala in ("ci", "demo", "release"):
        qc = _circuito_optimo(escala, pol)
        for nombre in ejecucion.FAKES:
            _, m, _ = tr.mejor_transpilacion(qc, ejecucion.backend_local(nombre))
            entradas[tr.clave(escala, nombre)] = {k: getattr(m, k) for k in
                                                   ("profundidad", "profundidad_2q", "compuertas_2q",
                                                    "compuertas_total", "esp", "ancho")}
            print(escala, nombre, entradas[tr.clave(escala, nombre)])
    v = versiones()
    doc = {"generada_utc": ahora_utc(), "motivo": a.motivo,
           "qiskit": v["qiskit"], "qiskit-ibm-runtime": v["qiskit-ibm-runtime"],
           "nivel_optimizacion": tr.NIVEL_OPTIMIZACION, "semillas": list(tr.SEMILLAS_TRANSPILADOR),
           "entradas": entradas}
    tr.RUTA_LINEA_BASE.parent.mkdir(exist_ok=True)
    tr.RUTA_LINEA_BASE.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("escrito", tr.RUTA_LINEA_BASE)
    return 0


def cmd_deriva(a) -> int:
    """Transpila sin ejecutar y compara con la línea base. Con --real usa la
    configuración de los equipos IBM (no consume tiempo de QPU)."""
    pol = flujo.cargar_politicas()
    qc = _circuito_optimo(a.escala, pol)
    if a.real:
        bks, _ = ejecucion.backends_ibm(pol["escalas"]["release"]["candidatos"])
    else:
        bks = [ejecucion.backend_local(n) for n in ejecucion.FAKES]
    salida, peor = [], "pasa"
    orden = {"pasa": 0, "sin_linea_base": 0, "advierte": 1, "falla": 2}
    for b in bks:
        _, m, _ = tr.mejor_transpilacion(qc, b)
        nombre_lb = b.name.replace("ibm_", "fake_") if a.real else b.name
        d = tr.evaluar_deriva(m, a.escala, nombre_lb)
        salida.append({"backend": b.name, "comparado_con": nombre_lb, "metricas": m.a_dict(), "deriva": d})
        if orden[d["veredicto"]] > orden[peor]:
            peor = d["veredicto"]
        print(f"{b.name:16s} prof={m.profundidad:4d} 2q={m.compuertas_2q:4d} "
              f"esp={m.esp if m.esp is None else round(m.esp, 4)} -> {d['veredicto']}")
    if a.salida:
        Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
        Path(a.salida).write_text(json.dumps({"fecha_utc": ahora_utc(), "escala": a.escala,
                                              "real": a.real, "versiones": versiones(),
                                              "resultados": salida, "veredicto": peor},
                                             ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 1 if peor == "falla" else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hqdevops")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("ejecutar")
    e.add_argument("--escala", choices=["ci", "demo", "release"], required=True)
    e.add_argument("--salida", help="directorio de evidencias (por defecto evidencias/)")
    e.add_argument("--confirmar-hardware", action="store_true")
    e.add_argument("--simular-hardware", action="store_true",
                   help="release con perfiles FakeBackend en lugar de los equipos IBM")
    e.set_defaults(f=cmd_ejecutar)
    lb = sub.add_parser("linea-base")
    lb.add_argument("--motivo", required=True, help="por qué se actualiza la línea base")
    lb.set_defaults(f=cmd_linea_base)
    d = sub.add_parser("deriva")
    d.add_argument("--escala", choices=["ci", "demo", "release"], required=True)
    d.add_argument("--real", action="store_true")
    d.add_argument("--salida")
    d.set_defaults(f=cmd_deriva)
    a = ap.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
