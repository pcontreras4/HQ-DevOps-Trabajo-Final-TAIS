# ADR-0006: Optimizar parámetros en simulador y muestrear en hardware

- **Estado:** Aceptado
- **Fecha:** 2026-12-12
- **Fase del cap. 4:** 4.3.4.7 Ejecución (los algoritmos variacionales alternan procesamiento cuántico y clásico)
- **Requisitos relacionados:** RNF-02, RNF-03

## Contexto

En QAOA el bucle variacional evalúa el circuito decenas de veces mientras el optimizador clásico ajusta (γ, β). Cada evaluación en hardware es un trabajo con espera en cola y consumo de cuota. Con 10 minutos de QPU por ciclo (ADR-0003), un bucle completo de 18 qubits en hardware es inviable.

## Decisión

1. Los parámetros (γ, β) se optimizan con COBYLA sobre el valor esperado exacto del corte en simulador de vector de estado (sin ruido). Con 18 qubits el vector tiene 2^18 ≈ 262 000 amplitudes, lo que cabe sin problema en el runner de GitHub Actions.
2. Varias semillas de inicio (al menos 10) para no quedar en un mínimo local; se guarda la mejor y el registro completo de iteraciones.
3. En hardware solo se ejecuta la etapa de muestreo con los parámetros óptimos (transferencia de parámetros).
4. Se registran los parámetros, la semilla y la versión del optimizador para que la ejecución sea reproducible.

## Alternativas consideradas

- **Bucle completo en hardware:** fiel al algoritmo híbrido, pero excede la cuota.
- **Parámetros fijos de literatura para grafos regulares:** no aplican directamente a un grafo ponderado e irregular.

## Consecuencias

- **Limitación declarada:** en hardware no se corre el bucle cuántico-clásico completo, solo su última evaluación. Los parámetros óptimos sin ruido pueden no ser óptimos con ruido; la diferencia entre el *approximation ratio* ideal y el de hardware mide precisamente ese efecto, y se reporta.
- En simulador sí se ejecuta el bucle híbrido completo, lo que permite mostrar la alternancia de 4.3.4.7.
