# ADR-0004: Selección de backend al estilo NISQ Analyzer

- **Estado:** Aceptado
- **Fecha:** 2026-12-12
- **Fase del cap. 4:** 4.3.4.5 Selección de hardware cuántico
- **Requisitos relacionados:** RF-04, RNF-04

## Contexto

Los equipos NISQ se recalibran periódicamente y sus características cambian (cap. 4, 4.3.4.5). Elegir siempre el mismo equipo ignora esa variación. El NISQ Analyzer (Salm et al., 2020) transpila el circuito para cada equipo candidato, obtiene ancho y profundidad y los compara con lo que el equipo puede ejecutar.

## Decisión

El selector (`hqdevops/selector.py`, fase 3) sigue tres pasos y guarda cada valor intermedio como evidencia:

1. **Transpilar** el circuito QAOA para cada candidato con el mismo *pass manager* (nivel de optimización 3) y semillas fijas; se toma la mejor de k = 5 semillas por candidato.
2. **Filtrar por factibilidad** (criterio del NISQ Analyzer):
   - ancho transpilado ≤ número de qubits del equipo;
   - profundidad transpilada ≤ profundidad máxima estimada, d_max = min(T1, T2) medio de los qubits asignados / duración media de una compuerta de dos qubits.
3. **Ordenar** los equipos factibles por probabilidad de éxito estimada (ESP), el producto de (1 − error) de cada compuerta y de cada medición del circuito transpilado, con los errores de la calibración vigente. Desempate: menos compuertas de dos qubits y luego menos trabajos en cola.

Candidatos por escala:

- CI y demo: perfiles de calibración guardados de equipos Heron (FakeBackends de `qiskit-ibm-runtime`), para que el selector se pruebe en cada commit sin conexión a IBM.
- Release y monitoreo: ibm_fez, ibm_kingston e ibm_marrakesh, con su calibración del momento.

## Alternativas consideradas

- **Equipo con menos cola (`least_busy`):** ignora la calidad de la calibración.
- **Solo quantum volume o EPLG del equipo:** métrica global que no depende del circuito concreto ni de los qubits que asigna el transpilador.

## Consecuencias

- La elección es explicable: el panel muestra la tabla de candidatos con ancho, profundidad, d_max, ESP y el ganador.
- La ESP es una estimación (supone errores independientes y no modela la decoherencia en espera ni el *crosstalk*); se usa para ordenar, no como predicción absoluta.

## Referencias

- M. Salm, J. Barzen, U. Breitenbücher, F. Leymann, B. Weder y K. Wild, "The NISQ Analyzer: Automating the selection of quantum computers for quantum algorithms," en *SummerSOC 2020*, CCIS, Springer, 2020, pp. 66–85.
