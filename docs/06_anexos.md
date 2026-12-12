# 6. Anexos

## Anexo A. Guía de reproducción para el evaluador

Cualquier afirmación del informe se puede verificar con estos pasos, sin credenciales de IBM.

| # | Qué verificar | Cómo |
|---|---|---|
| 1 | Integridad del caso de estudio | `python3 scripts/generar_caso.py --verificar` y `shasum -a 256 -c data/SHA256SUMS` |
| 2 | Óptimo exacto de cada escala | `pytest tests/test_caso.py` (tres cálculos independientes) |
| 3 | Que el circuito hace lo que dice | `pytest tests/test_qaoa.py` (NumPy frente a Qiskit, propiedades analíticas) |
| 4 | Puertas de calidad de la escala CI | `python -m hqdevops ejecutar --escala ci` (sale con código 1 si alguna falla) |
| 5 | Selector, ruido y mitigación | `python -m hqdevops ejecutar --escala demo` |
| 6 | Que la documentación no miente | `pytest tests/test_trazabilidad.py` (matriz de 27 fases, ADR y requisitos) |
| 7 | La aplicación completa | `docker compose up --build` y abrir http://localhost:8000 |
| 8 | Lo que pasó en GitHub | Pestaña Actions: cada ejecución deja las evidencias como artefactos; las de release están en `evidencias/release/` y en la Release |
| 9 | Una cifra concreta del informe | Buscar el `id` de la evidencia citada; el JSON trae SHA del commit, URL de la ejecución, versiones y semillas |

Requisito: Python 3.12 (mthree 3.0.0 no publica ruedas para versiones posteriores) o Docker.

## Anexo B. Versiones fijadas

| Paquete | Versión | Uso |
|---|---|---|
| qiskit | 2.6.3 | Circuito, transpilación |
| qiskit-aer | 0.18.4 | Simulación ideal y con ruido |
| qiskit-ibm-runtime | 0.52.1 | Sampler V2, FakeBackends, acceso a IBM Quantum |
| mthree | 3.0.0 | Mitigación de lectura M3 |
| numpy / scipy | 2.5.5 / 1.18.1 | Simulador exacto, COBYLA, χ² |
| fastapi / uvicorn | 0.168.0 / 0.56.0 | API REST |
| pytest / ruff | 9.2.0 / 0.17.7 | Pruebas y lint |
| Acciones de GitHub | checkout v7, setup-python v7, upload-artifact v7, download-artifact v8, upload-pages-artifact v5, deploy-pages v5 | Pipeline |

## Anexo C. Campos de una evidencia

| Campo | Contenido | Para qué sirve |
|---|---|---|
| `id`, `fecha_utc` | Identificador y hora | Citar la ejecución |
| `git.sha`, `git.run_url`, `git.commit_url` | Commit y ejecución del pipeline | Trazabilidad al código exacto |
| `versiones` | Python y paquetes | Reproducibilidad |
| `semillas` | Optimizador, simulador y transpilador | Reproducibilidad |
| `caso` | Ruta, SHA-256, óptimo exacto | Saber con qué datos se corrió |
| `etapas[]` | E1–E9 con fase del cap. 4, ADR, entradas, salidas, duración y estado | Trazabilidad cap. 4 ↔ ejecución |
| `resultados` | AR exacto, sin mitigar y mitigado; mejor asignación; χ²; Hellinger | Análisis |
| `conteos` | Conteos crudos del muestreo | Recalcular cualquier métrica |
| `puertas_calidad` | Cada regla, su requisito, su valor y si aprobó | Verificación |

El esquema formal está en `hqdevops/esquema_evidencia.json` y se valida en cada ejecución.

## Anexo D. Glosario

| Término | Significado en este trabajo |
|---|---|
| AR (*approximation ratio*) | ⟨C⟩ / C_max: corte esperado de la distribución medida dividido entre el corte máximo exacto |
| ESP | Probabilidad de éxito estimada: Π (1 − error) de las compuertas y mediciones del circuito transpilado |
| d_max | Profundidad máxima ejecutable estimada: min(T1, T2) medio / duración media de la compuerta de dos qubits |
| Deriva de transpilación | Variación relativa de profundidad o compuertas de dos qubits frente a la línea base versionada |
| FakeBackend | Perfil guardado de calibración y conectividad de un equipo real, usado para simular su ruido |
| M3 | *Matrix-free measurement mitigation* (Nation et al., 2021) |
| Puerta de calidad | Regla automática que hace fallar el pipeline si no se cumple un requisito |

## Anexo E. Correspondencia con las secciones del artículo

| Sección del artículo | Material del repositorio |
|---|---|
| Introducción y trabajos relacionados | Revisión de literatura (8 artículos) y matriz comparativa |
| Marco conceptual | Capítulo 4 y `docs/03_trazabilidad_cap4_devops.md` |
| Propuesta: HQ-DevOps | `docs/02_arquitectura.md`, ADR-0001 a ADR-0008 |
| Caso de estudio | ADR-0002, `data/`, `docs/01_requisitos.md` |
| Implementación | `docs/04_implementacion.md` |
| Resultados | `docs/05_resultados_y_discusion.md`, panel, evidencias |
| Amenazas a la validez y conclusiones | Sección 5.4 y 5.5 |
| Anexos | Este documento |
