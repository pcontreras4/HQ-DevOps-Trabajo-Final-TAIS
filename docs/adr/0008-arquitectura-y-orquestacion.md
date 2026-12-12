# ADR-0008: Arquitectura: núcleo Python, API REST en Docker, panel web y GitHub Actions

- **Estado:** Aceptado
- **Fecha:** 2026-12-12
- **Fase del cap. 4:** 4.3.2.3 Arquitectura y diseño; 4.3.3 Ciclo de vida del workflow cuántico; 4.3.5.1 Modelado de la topología; 4.3.5.2 Empaquetado
- **Requisitos relacionados:** RF-06, RF-07, RNF-05, RNF-06

## Contexto

Weder et al. (2021) sostienen que una aplicación híbrida necesita dos orquestaciones: la del flujo de ejecución (qué paso clásico o cuántico sigue) y la del aprovisionamiento (desplegar los componentes). El capítulo 4 (4.4) admite prescindir de un motor de workflows si el diseño no lo requiere.

## Decisión

| Componente | Tecnología | Responsabilidad |
|---|---|---|
| Núcleo `hqdevops` | Python 3.12, Qiskit 2.x, qiskit-aer, qiskit-ibm-runtime, mthree, SciPy | Caso, QAOA, selector, transpilación, ejecución, mitigación, métricas |
| Orquestador del flujo híbrido | Módulo `hqdevops/flujo.py`: secuencia explícita de etapas, cada una con su fase del cap. 4 | Primera orquestación (flujo de ejecución) |
| Pipeline | GitHub Actions | Segunda orquestación (construir, probar, desplegar) |
| API REST | FastAPI | Expone casos, ejecuciones y evidencias |
| Panel web | HTML + JavaScript sin paso de compilación, servido por la API | Visualiza grafo, etapas, evidencias y resultados |
| Empaquetado | Imagen Docker | Artefacto autocontenido (4.3.5.2) |
| Modelo de topología | `docker-compose.yml` más `deploy/topologia.yaml` (nodos y relaciones al estilo de la Fig. 4.6 del capítulo) | 4.3.5.1 |
| Evidencias | JSON por ejecución con SHA del commit, URL de la ejecución del pipeline, versiones y semillas | Trazabilidad y reproducibilidad (4.3.2.7) |

**Sin motor BPMN.** El flujo es lineal (preparar → seleccionar → transpilar → ejecutar → mitigar → evaluar). Un motor de workflows añadiría infraestructura sin beneficio para este caso. El orquestador conserva lo que el capítulo pide del workflow: etapas explícitas, registro de entradas y salidas de cada etapa (4.3.3.5) y un historial analizable (4.3.3.6).

**Secretos:** el token y el CRN de IBM solo existen como *secrets* de GitHub (`IBM_QUANTUM_TOKEN`, `IBM_QUANTUM_INSTANCE`) o variables de entorno; nunca se escriben en el repositorio, la imagen ni las evidencias.

## Alternativas consideradas

- **Camunda + OpenTOSCA (como en Weder et al., 2021):** más fiel al trabajo de referencia, pero desproporcionado para un flujo lineal y difícil de ejecutar en un runner de CI.
- **Streamlit para el panel:** más rápido de escribir, pero acopla la interfaz al núcleo y dificulta servir evidencias estáticas.

## Consecuencias

- Todo el sistema se levanta con `docker compose up` y el panel funciona también con evidencias descargadas del pipeline.
- La ausencia de un motor de workflows se declara como decisión de diseño, no como omisión.

## Referencias

- B. Weder, J. Barzen, F. Leymann y M. Zimmermann, "Hybrid quantum applications need two orchestrations in superposition: A software architecture perspective," en *Proc. IEEE ICWS 2021*, 2021, pp. 1–13.
- E. Moguel, J. Garcia-Alonso, M. Haghparast y J. M. Murillo, "Quantum microservices development and deployment," arXiv:2309.11926, 2023.
