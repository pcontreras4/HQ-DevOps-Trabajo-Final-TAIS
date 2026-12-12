"""Evidencia trazable de cada ejecución.

Fases del cap. 4: 4.3.2.7 Observabilidad y 4.3.3.5 Observabilidad del workflow
(registro de entradas y salidas de cada etapa). RNF-05.
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path

import jsonschema

from .caso import RAIZ

DIR_EVIDENCIAS = RAIZ / "evidencias"
RUTA_ESQUEMA = Path(__file__).with_name("esquema_evidencia.json")
PAQUETES = ("qiskit", "qiskit-aer", "qiskit-ibm-runtime", "mthree", "numpy", "scipy")
_PROHIBIDAS = ("IBM_QUANTUM_TOKEN", "IBM_QUANTUM_INSTANCE")


def info_git() -> dict:
    """SHA y referencia desde GitHub Actions o, en local, desde git."""
    if os.environ.get("GITHUB_SHA"):
        servidor = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
        repo = os.environ.get("GITHUB_REPOSITORY", "")
        run = os.environ.get("GITHUB_RUN_ID")
        return {
            "sha": os.environ["GITHUB_SHA"],
            "ref": os.environ.get("GITHUB_REF", ""),
            "evento": os.environ.get("GITHUB_EVENT_NAME", ""),
            "run_url": f"{servidor}/{repo}/actions/runs/{run}" if run else None,
            "commit_url": f"{servidor}/{repo}/commit/{os.environ['GITHUB_SHA']}",
        }

    def git(*args):
        try:
            return subprocess.check_output(["git", *args], cwd=RAIZ, text=True,
                                           stderr=subprocess.DEVNULL).strip()
        except (OSError, subprocess.CalledProcessError):
            return None

    sucio = git("status", "--porcelain")
    return {"sha": git("rev-parse", "HEAD"), "ref": git("rev-parse", "--abbrev-ref", "HEAD"),
            "evento": "local", "run_url": None, "commit_url": None,
            "cambios_sin_commit": bool(sucio)}


def versiones() -> dict:
    v = {"python": platform.python_version()}
    for p in PAQUETES:
        try:
            v[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            v[p] = None
    return v


def validar(evidencia: dict) -> None:
    esquema = json.loads(RUTA_ESQUEMA.read_text(encoding="utf-8"))
    jsonschema.validate(evidencia, esquema)
    texto = json.dumps(evidencia)
    for nombre in _PROHIBIDAS:  # RNF-07: ningún secreto en la evidencia
        valor = os.environ.get(nombre)
        if valor and valor in texto:
            raise ValueError(f"La evidencia contiene el valor de {nombre}")


def guardar(evidencia: dict, directorio: Path = DIR_EVIDENCIAS) -> Path:
    validar(evidencia)
    directorio.mkdir(parents=True, exist_ok=True)
    ruta = directorio / f"{evidencia['id']}.json"
    ruta.write_text(json.dumps(evidencia, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ruta


def ahora_utc() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
