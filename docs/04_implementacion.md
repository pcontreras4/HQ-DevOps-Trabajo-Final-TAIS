# 4. Implementación, pruebas y despliegue

**Fases del cap. 4:** 4.3.2.4 Implementación, 4.3.2.5 Pruebas, 4.3.2.6 Despliegue y las fases del ciclo del circuito y de operaciones que se indican en cada sección.

## 4.1 Módulos del núcleo `hqdevops`

| Módulo | Fase del cap. 4 | Qué hace | ADR |
|---|---|---|---|
| `caso.py` | 4.3.2.1, 4.3.4.4 | Carga `data/caso_*.json`, calcula cortes, interferencia y la fuerza bruta vectorizada | 0002 |
| `qaoa.py` | 4.3.4.2, 4.3.4.4, 4.3.4.7 | Circuito QAOA (H, RZZ, RX) sin referencias a hardware; simulador exacto propio en NumPy; optimización COBYLA acotada con rejilla 64 × 16 para p = 1 e INTERP para p > 1 | 0001, 0006 |
| `selector.py` | 4.3.4.5 | Selección de backend al estilo NISQ Analyzer: ancho, d_max y ESP | 0004 |
| `transpilacion.py` | 4.3.4.6, 4.3.5.5 | Transpilación nivel 3 con 5 semillas, métricas estructurales, ESP y deriva frente a `baselines/transpilacion.json` | 0007 |
| `ejecucion.py` | 4.3.4.7 | Un único `SamplerV2` para Aer, FakeBackends y hardware real; credenciales solo por variables de entorno | 0003, 0006 |
| `mitigacion.py` | 4.3.4.8 | M3 con calibración en los mismos qubits físicos | 0005 |
| `evaluacion.py` | 4.3.4.3, 4.3.2.8 | *Approximation ratio*, mejor asignación, prueba χ² (Cochran) y fidelidad de Hellinger | 0001 |
| `flujo.py` | 4.3.3.1–4.3.3.5 | Orquestador E1–E9: cada etapa registra tipo, fases, ADR, entradas, salidas y duración; guardia de cuota | 0003, 0008 |
| `evidencia.py` | 4.3.2.7 | JSON validado con `esquema_evidencia.json`; rechaza evidencias que contengan los valores de los secretos | 0008 |

Uso:

```bash
python -m hqdevops ejecutar --escala ci          # 5 nodos, simulador ideal, puertas de calidad
python -m hqdevops ejecutar --escala demo        # 10 nodos, ruido de equipos Heron + M3
python -m hqdevops ejecutar --escala release --simular-hardware   # ensayo de 18 nodos sin cuota
python -m hqdevops ejecutar --escala release --confirmar-hardware # solo en el pipeline de release
python -m hqdevops deriva --escala release [--real]               # deriva sin ejecutar
```

## 4.2 Mediciones obtenidas durante el desarrollo

Ejecuciones locales del 12 de diciembre de 2026 con las versiones fijadas en `requirements.txt`. Las cifras definitivas son las de las evidencias del pipeline (sección 6), que llevan SHA del commit y enlace a la ejecución.

**Optimización (simulador exacto, p = 1).**

| Escala | γ | β | AR exacto ⟨C⟩/C_max | P(óptimo) | Evaluaciones |
|---|---|---|---|---|---|
| CI (5) | 3,011 | 0,325 | 0,8706 | 0,160 | 2 151 |
| Demo (10) | 3,560 | 0,338 | 0,8559 | 0,020 | 2 278 |
| Release (18) | 3,813 | 0,345 | 0,8247 | 0,0005 | 1 566 |

Con p = 2 (arranque INTERP) el AR exacto sube a 0,9156 (CI) y 0,8975 (demo). Los parámetros óptimos son casi iguales en las tres escalas (γ ≈ 3,0–3,8, β ≈ 0,33), lo que respalda la transferencia de parámetros de ADR-0006.

**Selección de backend (perfiles de calibración FakeBackend).** Los tres equipos Heron r2 comparten el mapa de acoplamiento, por eso la transpilación da la misma profundidad y el mismo número de compuertas de dos qubits; lo que decide es la calibración (ESP):

| Escala | fake_fez (ESP) | fake_kingston (ESP) | fake_marrakesh (ESP) | Elegido | Profundidad / 2q |
|---|---|---|---|---|---|
| CI | 0,909 | 0,925 | 0,935 | marrakesh | 54 / 19 |
| Demo | 0,798 | 0,815 | 0,825 | marrakesh | 93 / 47 |
| Release | 0,608 | 0,666 | 0,650 | kingston | 146 / 96 |

**Resultados de muestreo (4 000 shots).**

| Escala | Backend | AR exacto | AR sin mitigar | AR mitigado (M3) | Mejor muestra / óptimo | χ² (p) |
|---|---|---|---|---|---|---|
| CI | Aer ideal | 0,8706 | 0,8680 | — | 1,000 (óptimo) | 0,49 |
| Demo | fake_marrakesh (ruido) | 0,8559 | 0,8385 | 0,8428 | 1,000 (óptimo) | — |
| Release (ensayo) | fake_kingston (ruido) | 0,8247 | 0,8084 | 0,8084 | 0,9993 | — |

Lectura: el ruido resta entre 0,017 y 0,016 al AR; M3 recupera unas 0,004 en 10 qubits y prácticamente nada en 18, porque con 4 000 shots sobre 2^18 estados casi cada cadena aparece una sola vez (3 817 cadenas distintas) y la corrección en el subespacio observado tiene poco margen. La fidelidad de Hellinger solo es informativa cuando shots ≫ 2^n (CI: 0,998; demo: 0,925); en 18 qubits su valor bajo (0,086) se debe al muestreo, no al ruido.

## 4.3 Estrategia de pruebas (4.3.2.5 y 4.3.4.3)

80 pruebas en `tests/` (79 rápidas y 1 lenta con ruido). Se agrupan así:

| Tipo | Ejemplos | Archivo |
|---|---|---|
| Oráculos clásicos | Óptimo del JSON = fuerza bruta en NumPy = enumeración con itertools; corte + interferencia = W | `test_caso.py` |
| Verificación cruzada | Simulador NumPy = `Statevector` de Qiskit (error < 1e-12) para p = 1 y 2 | `test_qaoa.py` |
| Propiedades analíticas | Con γ = 0 o β = 0 el corte esperado es exactamente W/2 | `test_qaoa.py` |
| Aserciones estadísticas | χ²: tasa de falsos rechazos ≈ α en 200 repeticiones; potencia: detecta un error de signo en β | `test_evaluacion.py` |
| Selector y deriva | Umbrales pasa/advierte/falla; descarte por d_max; la transpilación reproduce la línea base | `test_transpilacion_selector.py` |
| Política de cuota | Release sin confirmación o sin credenciales falla antes de calcular; con shots excesivos se bloquea antes de muestrear | `test_flujo_politica_evidencia.py` |
| Integración | Flujo E1–E9 completo en CI y demo; reproducibilidad con la misma semilla | `test_flujo_politica_evidencia.py` |
| Contrato de la API | Endpoints, códigos 404/422, release no lanzable desde la API, panel servido | `test_api.py` |
| Topología y seguridad | `topologia.yaml` coherente con Dockerfile y compose; escáner de secretos con control positivo | `test_topologia.py` |
| Trazabilidad | La matriz cubre las 27 fases; las etapas citan fases y ADR existentes; las puertas citan requisitos definidos | `test_trazabilidad.py` |

Cobertura de líneas del núcleo: 83 % o más (el informe exacto queda como artefacto de cada ejecución del pipeline).

## 4.4 Pipeline (4.3.2.6, 4.3.5)

| Workflow | Disparador | Trabajos | Uso de QPU |
|---|---|---|---|
| `ci.yml` | push a main, PR, manual | calidad → escala CI → escala demo → deriva 18 qubits → Docker (compose + humo) → panel estático → GitHub Pages | 0 |
| `release.yml` | tag `v*` o manual con "usar-cuota" | suite completa → ensayo 18 con ruido ∥ hardware 18 → Release de GitHub con evidencias y commit de las evidencias en main | ≈ 22 s estimados (tope 60 s) |
| `monitor.yml` | lunes 08:00 (Lima) y manual | deriva contra perfiles guardados y contra la calibración real; versiona `monitoreo/` | 0 |

Los tres workflows se validaron con `actionlint` 1.7.12. La imagen Docker se construyó y probó localmente: arranca como usuario sin privilegios, el *healthcheck* pasa y `POST /api/ejecuciones` con la escala CI responde en unos 2 s.
