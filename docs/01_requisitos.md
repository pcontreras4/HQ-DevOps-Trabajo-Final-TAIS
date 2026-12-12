# 1. Análisis de requisitos

**Fase del cap. 4:** 4.3.2.1 Análisis de requisitos. El capítulo pide documentar los requisitos de forma medible para poder evaluarlos en la fase de análisis (4.3.2.8). Por eso cada requisito tiene un criterio de aceptación verificable y el lugar donde se verifica.

## 1.1 Problema y actores

Un operador de telecomunicaciones debe asignar uno de dos canales de frecuencia (A o B) a cada antena de una red urbana en Miraflores, Lima, de modo que la interferencia entre antenas del mismo canal sea mínima. El caso es sintético y realista (ADR-0002).

| Actor | Interés |
|---|---|
| Ingeniero de planificación radio | Obtener una asignación de canales y su interferencia residual |
| Desarrollador de software cuántico | Integrar cambios con la seguridad de que no rompen el algoritmo ni empeoran el circuito |
| Operaciones (DevOps) | Desplegar la aplicación, cuidar la cuota de QPU y monitorear los equipos |
| Evaluador del curso | Verificar cada afirmación con evidencia trazable |

## 1.2 Requisitos funcionales

| ID | Requisito | Criterio de aceptación | Dónde se verifica |
|---|---|---|---|
| RF-01 | Leer un caso (sitios, aristas, pesos) y construir el problema MaxCut ponderado | El peso total y el corte de cualquier asignación coinciden con el cálculo independiente de `data/caso_*.json` | Pruebas unitarias (fase 4) |
| RF-02 | Resolver el caso con QAOA y devolver la mejor asignación muestreada, su corte y su interferencia | Respuesta con asignación, corte, interferencia y *approximation ratio* | Pruebas de integración y API |
| RF-03 | Calcular la referencia exacta por fuerza bruta para cualquier escala hasta 18 nodos | Coincide con `referencia_clasica` del caso | Pruebas unitarias |
| RF-04 | Seleccionar el backend entre varios candidatos y justificar la elección | Tabla de candidatos con ancho, profundidad, d_max, ESP y ganador (ADR-0004) | Evidencia JSON y panel |
| RF-05 | Aplicar mitigación de errores de lectura y reportar resultados con y sin mitigación | Ambos valores presentes en la evidencia de ejecuciones con ruido o en hardware | Evidencia JSON y panel |
| RF-06 | Exponer una API REST para consultar casos, lanzar ejecuciones en simulador y consultar evidencias | Contrato OpenAPI publicado y pruebas de la API en verde | Pruebas de la API (fase 5) |
| RF-07 | Mostrar un panel con selector de escala, grafo coloreado por canal, tabla de etapas DevOps con su fase del cap. 4 y su evidencia, y tabla de resultados por backend y escala | Las cuatro vistas presentes y alimentadas por evidencias reales del pipeline | Revisión del panel (fase 5) |

## 1.3 Requisitos no funcionales

**Nota sobre RNF-01c (fijado en la fase 2 con mediciones).** El valor exacto del *approximation ratio* con los parámetros óptimos es 0,8706 (vector de estado). Con 4 000 *shots*, el desvío estándar del estimador es σ_C / (√4000 · C_max) ≈ 0,0023, de modo que el umbral 0,85 deja un margen de unos 9σ: solo falla si el circuito, el optimizador o el muestreo cambian de verdad, no por azar.

| ID | Atributo | Requisito y métrica | Umbral | Dónde se verifica |
|---|---|---|---|---|
| RNF-01 | Corrección | En la escala CI (5 nodos, simulador ideal), la mejor asignación muestreada es un óptimo exacto | 100 % de las ejecuciones de CI | Puerta de calidad en CI |
| RNF-01b | Corrección estadística | La distribución muestreada en simulador ideal es consistente con las probabilidades exactas del vector de estado (prueba χ² de bondad de ajuste) | No se rechaza H0 con α = 0,01 | Puerta de calidad en CI |
| RNF-01c | Calidad de la solución | *Approximation ratio* esperado ⟨C⟩ / C_max, estimado con 4 000 *shots* en simulador ideal, p = 1 | ≥ 0,85 (valor exacto medido: 0,8706; ver nota) | Puerta de calidad en CI |
| RNF-02 | Costo | Uso de QPU por release | ≤ 60 s estimados y ≤ 2 trabajos (ADR-0003) | Guardia de política antes de enviar |
| RNF-03 | Eficiencia del pipeline | Duración del workflow de CI por commit | ≤ 15 min en runner `ubuntu-latest` | Historial de GitHub Actions |
| RNF-04 | Calidad del circuito | Deriva de profundidad y de compuertas de dos qubits respecto de la línea base | Pasa ≤ +10 %, advierte ≤ +25 %, falla > +25 % (ADR-0007) | Puerta de calidad en CI y monitoreo semanal |
| RNF-05 | Trazabilidad | Cada evidencia incluye SHA del commit, URL de la ejecución del pipeline, versiones de paquetes, semillas, ADR y fase del cap. 4 | 100 % de las evidencias | Validación de esquema JSON en CI |
| RNF-06 | Reproducibilidad | `data/` se regenera byte a byte; las ejecuciones en simulador con la misma semilla dan el mismo resultado | Verificación en cada commit | `generar_caso.py --verificar` y pruebas |
| RNF-07 | Seguridad | Ningún secreto de IBM aparece en el repositorio, la imagen Docker, los registros ni las evidencias | 0 hallazgos | Escaneo de secretos en CI (fase 5) |
| RNF-08 | Portabilidad | La aplicación completa se levanta con un solo comando | `docker compose up` sin pasos manuales adicionales | Prueba de humo en CI (fase 5) |

## 1.4 Fuera de alcance

- Demostrar ventaja cuántica: con 18 nodos la fuerza bruta clásica es instantánea (ADR-0001).
- Planificación radio realista (relieve, potencia, patrones de antena) (ADR-0002).
- Bucle variacional completo en hardware (ADR-0006).

## 1.5 Prioridad (MoSCoW)

- **Debe:** RF-01 a RF-05, RNF-01 a RNF-02, RNF-04 a RNF-07.
- **Debería:** RF-06, RF-07, RNF-03, RNF-08.
- **Podría:** comparación p = 1 frente a p = 2; histórico de calibraciones de varias semanas.
