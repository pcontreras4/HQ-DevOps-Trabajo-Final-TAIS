"""API REST de HQ-DevOps (RF-06). Fase del cap. 4: 4.3.2.4 Implementación (software clásico)
y 4.3.2.6 Despliegue (se sirve desde el contenedor Docker).

    uvicorn api.main:app --port 8000      # documentación OpenAPI en /docs
"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from hqdevops import __version__, flujo

from . import datos

app = FastAPI(
    title="HQ-DevOps API",
    version=__version__,
    description="Aplicación híbrida clásico-cuántica (QAOA para asignación de canales) con "
                "trazabilidad al ciclo de vida del capítulo 4 de Weder et al. (2022).",
)


class PedidoEjecucion(BaseModel):
    escala: Literal["ci", "demo"]


@app.get("/api/salud")
def salud():
    return {"estado": "ok", "version": __version__}


@app.get("/api/casos")
def listar_casos():
    return datos.casos()


@app.get("/api/casos/{escala}")
def obtener_caso(escala: Literal["ci", "demo", "release"]):
    return datos.caso(escala)


@app.get("/api/trazabilidad")
def trazabilidad():
    return datos.trazabilidad()


@app.get("/api/evidencias")
def listar_evidencias():
    return datos.evidencias()


@app.get("/api/evidencias/ultima/{escala}")
def ultima(escala: Literal["ci", "demo", "release"]):
    d = datos.ultima_evidencia(escala)
    if d is None:
        raise HTTPException(404, f"No hay evidencias para la escala {escala}")
    return d


@app.get("/api/evidencias/{eid}")
def obtener_evidencia(eid: str):
    d = datos.evidencia(eid)
    if d is None:
        raise HTTPException(404, "Evidencia no encontrada")
    return d


@app.get("/api/resultados")
def resultados():
    return datos.resultados()


@app.get("/api/linea-base")
def linea_base():
    return datos.linea_base()


@app.get("/api/monitoreo")
def monitoreo():
    return datos.monitoreo()


@app.post("/api/ejecuciones", status_code=201)
def ejecutar(pedido: PedidoEjecucion):
    """Ejecuta el flujo E1..E9 en simulador. La escala release (hardware real) solo se
    lanza desde el pipeline de release, por la política de cuota (ADR-0003)."""
    doc = flujo.ejecutar(pedido.escala, directorio=datos.DIR_EVIDENCIAS / "api")
    return datos.resumen_evidencia(doc)


DIR_PANEL = Path(__file__).resolve().parents[1] / "panel"
if DIR_PANEL.exists():
    app.mount("/panel", StaticFiles(directory=DIR_PANEL, html=True), name="panel")


@app.get("/", include_in_schema=False)
def raiz():
    return RedirectResponse("/panel/")
