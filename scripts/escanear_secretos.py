#!/usr/bin/env python3
"""Escaneo simple de secretos en los archivos versionados (RNF-07).

Busca patrones de credenciales de IBM Cloud / IBM Quantum. Falla (código 1) si
encuentra alguno. No reemplaza a una herramienta dedicada, pero es transparente
y no depende de servicios externos.

    python scripts/escanear_secretos.py
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PATRONES = {
    # CRN de una instancia concreta (con cuenta y GUID), no el prefijo genérico.
    "CRN de instancia IBM": re.compile(r"crn:v1:bluemix:public:quantum-computing:[a-z-]+:a/[0-9a-f]{32}:[0-9a-f-]{36}"),
    # Asignación literal de un token/API key largo.
    "token literal": re.compile(r"""(?i)(token|api[_-]?key|apikey)\s*[:=]\s*["'][A-Za-z0-9_\-]{30,}["']"""),
    # API key de IBM Cloud (44 caracteres) junto a la palabra apikey.
    "API key IBM Cloud": re.compile(r"(?i)apikey[^A-Za-z0-9]{1,5}[A-Za-z0-9_\-]{44}\b"),
}
EXTENSIONES_BINARIAS = {".png", ".jpg", ".pdf", ".whl", ".gz"}


def archivos() -> list[Path]:
    try:
        salida = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                                         cwd=RAIZ, text=True)
        return [RAIZ / linea for linea in salida.splitlines() if linea]
    except (OSError, subprocess.CalledProcessError):
        return [p for p in RAIZ.rglob("*") if p.is_file() and ".git" not in p.parts]


def main() -> int:
    hallazgos = []
    for p in archivos():
        if p.suffix in EXTENSIONES_BINARIAS or not p.exists():
            continue
        try:
            texto = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for nombre, rx in PATRONES.items():
            for m in rx.finditer(texto):
                linea = texto.count("\n", 0, m.start()) + 1
                hallazgos.append(f"{p.relative_to(RAIZ)}:{linea}: posible {nombre}")
    if hallazgos:
        print("Posibles secretos encontrados:", *hallazgos, sep="\n  ")
        return 1
    print(f"OK: sin secretos en {len(archivos())} archivos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
