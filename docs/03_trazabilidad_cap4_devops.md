# 3. Matriz de trazabilidad: capítulo 4 ↔ pipeline HQ-DevOps

Esta matriz enlaza **cada fase** del ciclo de vida del capítulo 4 (Weder, Barzen, Leymann y Vietz, 2022) con la etapa del pipeline que la realiza, el artefacto del repositorio, el job de GitHub Actions que la ejecuta y la evidencia que deja. Es la misma tabla que muestra el panel web (RF-07), alimentada con evidencias reales.

**Estado:** D = diseñado (fase 1), I = implementado, V = verificado con evidencia del pipeline. La columna se actualiza al cerrar cada fase del proyecto. Estado al cierre de la fase 5 (12 dic 2026): todo implementado y probado localmente; pasa a V cuando el pipeline publica la evidencia correspondiente.

Abreviaturas de jobs: `ci` = workflow por commit; `rel` = workflow de release (tag `v*`); `mon` = workflow semanal de monitoreo.

## 3.1 Ciclo de vida envolvente (4.3.2)

| Sección | Fase | Etapa HQ-DevOps | Artefacto | Job | Evidencia | Literatura | Estado |
|---|---|---|---|---|---|---|---|
| 4.3.2.1 | Análisis de requisitos | Requisitos medibles con criterio y lugar de verificación | `docs/01_requisitos.md` | — (cada puerta de calidad cita su RNF) | IDs de requisito en pruebas y evidencias | [1] | I |
| 4.3.2.2 | División clásico-cuántica | Decidir QAOA y qué parte corre dónde | ADR-0001 | — | Enlace al ADR en la etapa del panel | [1], [4] | I |
| 4.3.2.3 | Arquitectura y diseño | Componentes, dos orquestaciones, topología | `docs/02_arquitectura.md`, ADR-0008 | — | Diagramas versionados | [6] | I |
| 4.3.2.4 | Implementación | Núcleo `hqdevops`, API y panel | `hqdevops/`, `api/`, `panel/` | `ci` (lint) | SHA del commit | [1] | I |
| 4.3.2.5 | Pruebas | Unitarias, estadísticas e integración | `tests/` | `ci` | Informe de pytest y cobertura | [1], [8] | I |
| 4.3.2.6 | Despliegue | Imagen Docker y `docker compose up` | `Dockerfile`, `docker-compose.yml` | `ci` (construcción y humo), `rel` | Digest de la imagen | [7] | I |
| 4.3.2.7 | Observabilidad | Evidencia JSON por ejecución y monitoreo | `hqdevops/evidencia.py`, `evidencias/` | `ci`, `rel`, `mon` | JSON con SHA, URL de ejecución, versiones y semillas | [8] | I |
| 4.3.2.8 | Análisis | AR por escala y backend, deriva histórica, revisión de umbrales | `docs/06_resultados.md`, panel | `rel`, `mon` | Tabla de resultados y series de deriva | [4], [8] | I |

## 3.2 Ciclo de vida del workflow cuántico (4.3.3)

Sin motor BPMN por decisión de diseño (ADR-0008; el capítulo lo admite en 4.4). El "modelo de workflow" es la secuencia de etapas E1 a E9 de `hqdevops/flujo.py`.

| Sección | Fase | Realización | Artefacto | Evidencia | Estado |
|---|---|---|---|---|---|
| 4.3.3.1 | Modelado | Secuencia explícita de etapas con entradas y salidas | `hqdevops/flujo.py`, tabla 2.3 | Lista de etapas en la evidencia | I |
| 4.3.3.2 | División clásico-cuántica | Cada etapa está marcada como clásica, cuántica o híbrida | `flujo.py` (atributo `tipo`) | Campo `tipo` por etapa | I |
| 4.3.3.3 | Refinamiento de TI | Cada etapa se enlaza a su implementación y backend concretos según la escala | `config/politicas.yaml` | Backend y versión por etapa | I |
| 4.3.3.4 | Despliegue | El flujo queda congelado en una versión (tag de Git); una versión nueva no altera ejecuciones previas | Tags `v*` | `git.ref` en la evidencia | I |
| 4.3.3.5 | Observabilidad | Registro de cada etapa (entradas, salidas, duración) | `evidencias/<id>.json` | Arreglo `etapas[]` | I |
| 4.3.3.6 | Análisis | Estadísticas de duración y resultados entre ejecuciones (audit trail = historial de evidencias) | Panel, `docs/06_resultados.md` | Series temporales | I |

## 3.3 Ciclo de vida del circuito cuántico (4.3.4)

| Sección | Fase | Etapa HQ-DevOps | Artefacto | Job | Evidencia | Literatura | Estado |
|---|---|---|---|---|---|---|---|
| 4.3.4.1 | División clásico-cuántica | QAOA híbrido en lugar de algoritmo puro | ADR-0001 | — | Enlace al ADR | [1], [4] | I |
| 4.3.4.2 | Implementación independiente del hardware | Circuito QAOA parametrizado construido desde el grafo, sin referencias a un equipo | `hqdevops/qaoa.py` | `ci` | Ancho y profundidad lógicos | [1] | I |
| 4.3.4.3 | Pruebas y verificación | Comparación con fuerza bruta (5 nodos) y prueba χ² contra el vector de estado exacto (aserción estadística) | `tests/` | `ci` | Estadístico χ², valor p, óptimo encontrado | [1] | I |
| 4.3.4.4 | Enriquecimiento del circuito | Los datos del caso (pesos de interferencia) fijan el hamiltoniano de costo; estado inicial uniforme | `data/`, `hqdevops/caso.py` | `ci` | Hash SHA-256 del caso usado | [1] | I |
| 4.3.4.5 | Selección de hardware | Transpilar para cada candidato, filtrar por ancho y d_max, ordenar por ESP | `hqdevops/selector.py`, ADR-0004 | `ci` (perfiles Fake), `rel` (equipos reales) | Tabla de candidatos y ganador | [5] | I |
| 4.3.4.6 | Optimización y compilación | Transpilación nivel 3 con semilla fija; deriva contra línea base | `hqdevops/transpilacion.py`, `baselines/`, ADR-0007 | `ci`, `mon` | Profundidad, compuertas 2q, ESP, % de deriva y veredicto | [8] | I |
| 4.3.4.7 | Ejecución | Bucle híbrido en simulador; muestreo final en Aer, FakeBackend o QPU | `hqdevops/ejecucion.py`, ADR-0006 | `ci`, `rel` | ID de trabajo, *shots*, tiempo de QPU | [1], [4] | I |
| 4.3.4.8 | Mitigación de errores | M3 con calibración en el mismo equipo; AR con y sin mitigación | `hqdevops/mitigacion.py`, ADR-0005 | `ci` (ruido simulado), `rel` | AR sin y con mitigación | [4] | I |

## 3.4 Ciclo de vida de operaciones (4.3.5)

| Sección | Fase | Etapa HQ-DevOps | Artefacto | Job | Evidencia | Literatura | Estado |
|---|---|---|---|---|---|---|---|
| 4.3.5.1 | Modelado de la topología | Nodos y relaciones *hostedOn*, *connectsTo*, *dependsOn* | `deploy/topologia.yaml`, `docker-compose.yml` | `ci` (validación) | Archivo versionado | [6] | I |
| 4.3.5.2 | Empaquetado | Imagen Docker autocontenida con núcleo, API, panel y casos | `Dockerfile` | `ci`, `rel` | Digest de la imagen y SBOM | [6], [7] | I |
| 4.3.5.3 | Especificación de políticas | Qué evento usa qué backend; topes de cuota de QPU | `config/politicas.yaml`, ADR-0003 | `rel` (guardia) | Estimación de uso frente a tope | [1] | I |
| 4.3.5.4 | Despliegue | `docker compose up`; release etiquetada | `docker-compose.yml` | `rel` | Release de GitHub con evidencias adjuntas | [7] | I |
| 4.3.5.5 | Observabilidad | Calibración semanal de los 3 equipos y deriva contra configuración real | `monitor.yml` | `mon` | Instantánea de calibración y deriva | [5], [8] | I |

## 3.5 Cobertura

- Las 27 fases de los ciclos envolvente, de workflow, de circuito y de operaciones tienen una etapa, un artefacto y una evidencia asignados.
- El ciclo de vida del software clásico (API y panel) sigue prácticas estándar (pruebas, lint, contenedor) y no se detalla, igual que en el capítulo (4.3.1).
- Desviaciones declaradas: sin motor BPMN (ADR-0008); bucle variacional en hardware reducido al muestreo final (ADR-0006).

## Referencias de la columna "Literatura"

[1] Weder et al., 2020, *The quantum software lifecycle* · [4] Leymann y Barzen, 2020 · [5] Salm et al., 2020, *NISQ Analyzer* · [6] Weder et al., 2021, *Two orchestrations* · [7] Moguel et al., 2023 · [8] Peltonen et al., 2026. Numeración de la revisión de literatura del trabajo; referencias completas en [referencias.md](referencias.md).
