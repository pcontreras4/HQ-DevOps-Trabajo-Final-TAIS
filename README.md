# HQ-DevOps: ciclo de vida DevOps para una aplicación híbrida clásico-cuántica
Demo en clase"
Trabajo final del curso **Tópicos Avanzados de Ingeniería de Software**. Implementa y hace verificable el ciclo de vida de software cuántico del capítulo 4 de *Quantum Software Engineering* (Weder, Barzen, Leymann y Vietz, 2022) mediante un pipeline DevOps real sobre GitHub Actions.

**Caso de estudio:** asignar uno de dos canales de frecuencia a antenas de una red urbana sintética en Miraflores (Lima) para minimizar la interferencia. El problema es MaxCut ponderado y se resuelve con QAOA en Qiskit.

| Escala | Antenas (qubits) | Dónde se ejecuta | Cuándo |
|---|---|---|---|
| CI | 5 | Simulador ideal; se compara con el óptimo exacto | Cada commit |
| Demo | 10 | Simulador con ruido de un equipo Heron (FakeBackend) | Cada commit |
| Release | 18 | Hardware IBM real (ibm_fez, ibm_kingston o ibm_marrakesh, según el selector) | Solo al publicar un tag `v*` |

## Estado del proyecto

| Fase | Contenido | Estado |
|---|---|---|
| 1 | Requisitos, arquitectura, ADR, matriz cap. 4 ↔ DevOps, caso de estudio | Completa |
| 2 | Núcleo QAOA/MaxCut | Completa |
| 3 | Selector de backend, transpilación, deriva y mitigación M3 | Completa |
| 4 | Pruebas (80, incluida la trazabilidad automática) | Completa |
| 5 | API REST, Docker, panel web y CI/CD (3 workflows) | Completa |
| 6 | Resultados en hardware real y anexos | Completa (v0.5.0 en ibm_kingston) |

## Documentación

1. [Requisitos medibles](docs/01_requisitos.md) (cap. 4, 4.3.2.1)
2. [Arquitectura y diseño](docs/02_arquitectura.md) (4.3.2.3)
3. [Matriz de trazabilidad cap. 4 ↔ pipeline](docs/03_trazabilidad_cap4_devops.md): las 27 fases del capítulo con su etapa, artefacto, job y evidencia
4. [Implementación, pruebas y despliegue](docs/04_implementacion.md) (mediciones, estrategia de pruebas, pipeline)
5. [Resultados y discusión](docs/05_resultados_y_discusion.md) (defecto detectado por el pipeline, AR por escala, amenazas a la validez, cumplimiento de requisitos)
6. [Anexos](docs/06_anexos.md) (guía de reproducción para el evaluador, versiones, campos de la evidencia, glosario)
7. [Registro de decisiones (ADR)](docs/adr/README.md)
8. [Referencias](docs/referencias.md)

## Uso rápido

```bash
# Con Docker (API + panel en http://localhost:8000)
docker compose up --build

# Sin Docker (Python 3.12)
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -m "not lento"                       # 79 pruebas rápidas
python -m hqdevops ejecutar --escala ci     # flujo E1–E9 con puertas de calidad
uvicorn api.main:app --port 8000            # API (documentación en /docs) y panel en /panel/
```

## Pipeline

| Evento | Workflow | Qué hace | QPU |
|---|---|---|---|
| Cada push / PR | `ci.yml` | Lint, datos, secretos, pruebas, QAOA 5 y 10 nodos, deriva 18 qubits, Docker, panel | No |
| Tag `v*` | `release.yml` | Suite completa, ensayo con ruido y **QAOA 18 nodos en IBM real** con M3; Release con evidencias | Sí (tope 60 s) |
| Lunes 08:00 Lima | `monitor.yml` | Deriva frente a la calibración real de los 3 equipos | No |

## Verificar el caso de estudio

Los datos de `data/` se generan de forma determinista y solo con la biblioteca estándar de Python:

```bash
python3 scripts/generar_caso.py --verificar   # regenera y compara byte a byte
sha256sum --check data/SHA256SUMS             # en macOS: shasum -a 256 -c data/SHA256SUMS
```

Cada archivo `data/caso_*.json` incluye el óptimo exacto calculado por fuerza bruta, que sirve de referencia para medir el *approximation ratio* de QAOA.

| Escala | Nodos | Aristas | Peso total | Corte máximo | Interferencia mínima |
|---|---|---|---|---|---|
| CI | 5 | 7 | 1,059 | 0,796 | 0,263 |
| Demo | 10 | 15 | 2,073 | 1,646 | 0,427 |
| Release | 18 | 27 | 3,285 | 2,674 | 0,611 |

> Los sitios son sintéticos: están junto a lugares públicos de Miraflores para que las distancias sean realistas, pero no son antenas reales de ningún operador.

## Credenciales de IBM Quantum

El pipeline lee el token y el CRN de la instancia desde los *secrets* del repositorio `IBM_QUANTUM_TOKEN` e `IBM_QUANTUM_INSTANCE`. Nunca se escriben en el código, la imagen Docker ni las evidencias.
