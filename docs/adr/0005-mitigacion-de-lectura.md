# ADR-0005: Mitigación de errores de lectura con M3

- **Estado:** Aceptado
- **Fecha:** 2026-12-12
- **Fase del cap. 4:** 4.3.4.8 Mitigación de errores
- **Requisitos relacionados:** RF-05, RNF-04

## Contexto

En hardware NISQ los errores de lectura distorsionan la distribución de asignaciones que entrega QAOA. El capítulo 4 (4.3.4.8) describe la mitigación de lectura: preparar estados conocidos, medirlos y usar esos datos para corregir la distribución. Leymann y Barzen (2020) explican que la matriz de calibración cambia con el tiempo, así que debe medirse cerca de la ejecución.

Para 18 qubits la matriz completa tendría 2^18 × 2^18 entradas, lo que no es viable.

## Decisión

Usar **M3 (matrix-free measurement mitigation)** de Nation et al. (2021), paquete `mthree`:

- calibra solo los qubits físicos que mide el circuito, en el mismo equipo y en la misma sesión de la ejecución;
- resuelve el sistema solo en el subespacio de cadenas observadas, por lo que escala a 18 qubits;
- entrega una cuasi-distribución corregida.

El pipeline reporta **siempre ambos valores**: *approximation ratio* sin mitigar y mitigado, sobre los mismos *shots*. En simulador ideal la mitigación no se aplica (no hay error de lectura) y en simulador con ruido se aplica con la calibración del modelo de ruido.

## Alternativas consideradas

- **Matriz completa o tensorizada propia:** la completa no escala; la tensorizada ignora correlaciones. Se mantiene como respaldo si `mthree` resultara incompatible con la versión de Qiskit fijada (se comprueba en la fase 3).
- **TREX / opciones de resiliencia del Estimator de IBM:** corrigen valores esperados, pero aquí se necesita la distribución de asignaciones para obtener el corte de la mejor solución.
- **ZNE o PEC:** multiplican el número de circuitos y el tiempo de QPU, incompatibles con la política de ADR-0003.

## Consecuencias

- La calibración de M3 consume tiempo de QPU; se cuenta en el tope de la política.
- Una cuasi-distribución puede tener valores negativos pequeños; el cálculo del corte esperado usa la cuasi-distribución tal cual y además su proyección a la distribución de probabilidad más cercana, y se reportan ambos.

## Referencias

- P. D. Nation, H. Kang, N. Sundaresan y J. M. Gambetta, "Scalable mitigation of measurement errors on quantum computers," *PRX Quantum*, vol. 2, 040326, 2021.
- F. Leymann y J. Barzen, "The bitter truth about gate-based quantum algorithms in the NISQ era," *Quantum Sci. Technol.*, vol. 5, no. 4, 044007, 2020.
