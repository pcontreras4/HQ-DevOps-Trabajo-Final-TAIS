# ADR-0001: Resolver la asignación de canales con QAOA (algoritmo híbrido variacional)

- **Estado:** Aceptado
- **Fecha:** 2026-12-12
- **Fase del cap. 4:** 4.3.2.2 División clásico-cuántica (ciclo envolvente) y 4.3.4.1 División clásico-cuántica (ciclo del circuito)
- **Requisitos relacionados:** RF-01, RF-02, RNF-01

## Contexto

El problema funcional (RF-01) es asignar uno de dos canales de frecuencia a cada antena minimizando la interferencia entre antenas del mismo canal. Con el modelo de ADR-0002 esto es exactamente MaxCut ponderado, un problema NP-difícil en general.

El capítulo 4 pide decidir, por un lado, qué partes de la aplicación se ejecutan en el computador cuántico y cuáles en el clásico (4.3.2.2) y, por otro, si se usa un algoritmo cuántico puro o uno híbrido (4.3.4.1). En la era NISQ los circuitos profundos no sobreviven al ruido, por lo que los algoritmos híbridos de poca profundidad son la opción realista (Leymann y Barzen, 2020).

## Decisión

1. Usar el **Quantum Approximate Optimization Algorithm (QAOA)** de Farhi et al. (2014) con profundidad p = 1 como configuración base (p = 2 solo en simulador, como comparación).
2. División resultante:

| Parte | Dónde se ejecuta | Motivo |
|---|---|---|
| Lectura del caso y construcción del grafo | Clásico | Datos tabulares, sin ventaja cuántica |
| Construcción del hamiltoniano de costo a partir del grafo | Clásico | Transformación determinista |
| Preparación del estado y operadores de costo y mezcla | Cuántico | Núcleo del algoritmo |
| Optimización de (γ, β) | Clásico (COBYLA, SciPy) | Bucle variacional; ver ADR-0006 |
| Muestreo del estado final | Cuántico | Produce las asignaciones candidatas |
| Mitigación de lectura | Clásico (posprocesamiento) | ADR-0005 |
| Cálculo del corte y del *approximation ratio* | Clásico | Evaluación del resultado |
| Referencia exacta por fuerza bruta | Clásico | Oráculo de verificación (RNF-01) |

## Alternativas consideradas

- **Algoritmo puro (búsqueda de Grover sobre asignaciones):** requiere un oráculo de comparación y circuitos muy profundos; inviable en hardware NISQ para 18 qubits.
- **Quantum annealing:** el capítulo lo menciona (4.3.2.2), pero el plan Open de IBM solo ofrece hardware de compuertas.
- **Solo clásico:** para 18 nodos la fuerza bruta (2^17 asignaciones) tarda menos de un segundo. Se usa como referencia, no como competidor: el objetivo del trabajo es el ciclo de vida DevOps, no demostrar ventaja cuántica.

## Consecuencias

- Positivas: circuito poco profundo; el número de qubits es igual al número de antenas (5, 10, 18), lo que permite escalar el mismo código en las tres escalas.
- Negativas: QAOA p = 1 es aproximado; el *approximation ratio* esperado es menor que 1 incluso sin ruido. Por eso se compara siempre contra el óptimo exacto.
- **Limitación declarada:** el caso no muestra ventaja cuántica. Se dice explícitamente en el informe.

## Trazabilidad

Implementación prevista: `hqdevops/qaoa.py` (fase 2). Evidencia en el panel: etapa "División clásico-cuántica" enlaza a este ADR.

## Referencias

- E. Farhi, J. Goldstone y S. Gutmann, "A quantum approximate optimization algorithm," arXiv:1411.4028, 2014.
- F. Leymann y J. Barzen, "The bitter truth about gate-based quantum algorithms in the NISQ era," *Quantum Sci. Technol.*, vol. 5, no. 4, 044007, 2020.
- B. Weder, J. Barzen, F. Leymann y D. Vietz, "Quantum software development lifecycle," en *Quantum Software Engineering*, Springer, 2022, cap. 4.
