# 2. Arquitectura y diseño

**Fase del cap. 4:** 4.3.2.3 Arquitectura y diseño. Decisiones de respaldo: ADR-0001 (división), ADR-0008 (arquitectura).

## 2.1 Vista de componentes

```mermaid
flowchart LR
    subgraph Repo["Repositorio GitHub"]
        D[data/ caso Miraflores<br/>+ SHA256SUMS]
        A[docs/adr/]
        B[baselines/transpilacion.json]
        P[config/politicas.yaml]
    end
    subgraph Nucleo["Núcleo hqdevops (Python)"]
        C1[caso.py<br/>grafo y MaxCut]
        C2[qaoa.py<br/>circuito y optimización]
        C3[selector.py<br/>NISQ Analyzer]
        C4[transpilacion.py<br/>métricas y deriva]
        C5[ejecucion.py<br/>Sampler: Aer / Fake / IBM]
        C6[mitigacion.py<br/>M3]
        C7[evidencia.py<br/>JSON trazable]
        F[flujo.py<br/>orquestador de etapas]
    end
    API[API REST<br/>FastAPI] --> F
    UI[Panel web] --> API
    F --> C1 --> C2 --> C3 --> C4 --> C5 --> C6 --> C7
    D --> C1
    B --> C4
    P --> C5
    C5 -. solo en release .-> IBM[(IBM Quantum<br/>ibm_fez / ibm_kingston / ibm_marrakesh)]
    C5 --> AER[(Qiskit Aer<br/>ideal y con ruido)]
```

## 2.2 Las dos orquestaciones (Weder et al., 2021)

| Orquestación | Qué coordina | Implementación |
|---|---|---|
| Flujo de ejecución híbrida | Pasos clásicos y cuánticos de una ejecución: preparar, seleccionar, transpilar, ejecutar, mitigar, evaluar | `hqdevops/flujo.py`; cada etapa registra entradas, salidas, duración y fase del cap. 4 |
| Aprovisionamiento y entrega | Construir, probar, empaquetar, desplegar y monitorear | GitHub Actions (`ci.yml`, `release.yml`, `monitor.yml`) y Docker |

## 2.3 Etapas del flujo de ejecución

| # | Etapa | Clásico / cuántico | Entrada | Salida (evidencia) | Fase del cap. 4 |
|---|---|---|---|---|---|
| E1 | Cargar caso | Clásico | `data/caso_*.json` | Grafo, W, óptimo exacto | 4.3.2.1, 4.3.4.4 |
| E2 | Construir circuito QAOA | Clásico (genera el circuito) | Grafo, p | Circuito parametrizado, ancho, profundidad lógica | 4.3.4.2, 4.3.4.4 |
| E3 | Optimizar (γ, β) | Híbrido en simulador | Circuito | Parámetros, ⟨C⟩, historial de iteraciones | 4.3.4.7 |
| E4 | Seleccionar backend | Clásico | Circuito, candidatos y calibración | Tabla de candidatos y ganador | 4.3.4.5 |
| E5 | Transpilar y medir deriva | Clásico | Circuito, backend | Profundidad, compuertas 2q, ESP, deriva vs. línea base | 4.3.4.6 |
| E6 | Ejecutar (muestrear) | Cuántico | Circuito transpilado, parámetros, *shots* | Conteos, ID de trabajo, tiempo de QPU | 4.3.4.7 |
| E7 | Mitigar lectura | Clásico (+ calibración cuántica) | Conteos, calibración M3 | Cuasi-distribución mitigada | 4.3.4.8 |
| E8 | Evaluar | Clásico | Distribuciones, óptimo | Mejor asignación, AR con y sin mitigación, χ² | 4.3.4.3, 4.3.2.8 |
| E9 | Registrar evidencia | Clásico | Todo lo anterior | `evidencias/<id>.json` | 4.3.2.7, 4.3.3.5 |

## 2.4 Modelo de topología (al estilo de la Fig. 4.6 del capítulo)

```mermaid
flowchart TB
    UI["Panel web<br/>(HTML+JS estático)"] -- connectsTo --> API
    API["API REST<br/>(FastAPI, puerto 8000)"] -- hostedOn --> PY["Runtime Python<br/>(3.12)"]
    NUC["Núcleo hqdevops<br/>(Qiskit 2.x)"] -- hostedOn --> PY
    API -- dependsOn --> NUC
    PY -- hostedOn --> DOCK["Contenedor Docker<br/>(python:3.12-slim)"]
    DOCK -- hostedOn --> ENG["Docker Engine"]
    NUC -- connectsTo --> IBMQ["IBM Quantum Platform<br/>(qiskit-ibm-runtime)<br/>Propiedades: IBM_QUANTUM_TOKEN, IBM_QUANTUM_INSTANCE"]
```

En la fase 5 este modelo se materializa en `docker-compose.yml` y se describe en `deploy/topologia.yaml`, con las mismas relaciones *hostedOn*, *connectsTo* y *dependsOn* del capítulo.

## 2.5 Vista del pipeline DevOps

```mermaid
flowchart LR
    subgraph CI["push / pull_request (sin cuota)"]
        L[Lint y verificación<br/>de data/] --> U[Pruebas unitarias]
        U --> Q5[QAOA 5 nodos<br/>simulador ideal<br/>χ², óptimo, AR]
        U --> Q10[QAOA 10 nodos<br/>FakeBackend con ruido<br/>selector + M3]
        Q5 --> DR[Deriva de<br/>transpilación]
        Q10 --> DR
        DR --> DK[Construir imagen<br/>Docker + prueba de humo]
        DK --> EV[Publicar evidencias]
    end
    subgraph REL["tag v* (con cuota)"]
        G[Guardia de política<br/>de cuota] --> S18[Selector sobre<br/>3 equipos reales] --> H18[QAOA 18 nodos<br/>en QPU + M3] --> EV2[Evidencias de release]
    end
    subgraph MON["semanal (sin cuota)"]
        CAL[Calibración de<br/>los 3 equipos] --> DR2[Deriva contra<br/>configuración real]
    end
```

## 2.6 Esquema de la evidencia

Cada ejecución produce un JSON con, al menos: `id`, `fecha_utc`, `escala`, `backend`, `git.sha`, `git.ref`, `pipeline.run_url`, `versiones` (python, qiskit, qiskit-aer, qiskit-ibm-runtime, mthree), `semillas`, `etapas[]` (cada una con `fase_cap4`, `adr`, `entradas`, `salidas`, `duracion_s`) y `resultados` (corte, interferencia, AR sin y con mitigación, χ² cuando aplica). El esquema se fijará como JSON Schema en la fase 2 y se valida en CI (RNF-05).
