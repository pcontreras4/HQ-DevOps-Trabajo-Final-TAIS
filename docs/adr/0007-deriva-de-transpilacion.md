# ADR-0007: Vigilar la deriva de transpilación con línea base y umbrales

- **Estado:** Aceptado
- **Fecha:** 2026-12-12
- **Fase del cap. 4:** 4.3.4.6 Optimización y compilación; 4.3.5.5 Observabilidad; 4.3.2.8 Análisis
- **Requisitos relacionados:** RNF-04, RNF-05

## Contexto

El mismo circuito puede transpilarse de forma distinta cuando cambia la versión de Qiskit, el *pass manager* o la calibración del equipo. Peltonen et al. (2026) llaman a esto deriva de transpilación y proponen detectarla en CI/CD comparando métricas estructurales contra una línea base aprobada.

## Decisión

1. **Métricas** por escala y backend: profundidad total, profundidad de compuertas de dos qubits, número de compuertas de dos qubits, número total de compuertas y ESP (ADR-0004).
2. **Línea base** versionada en `baselines/transpilacion.json`, con la versión de Qiskit y la semilla con las que se obtuvo. Solo se actualiza mediante un commit explícito que explique el motivo.
3. **Cálculo de deriva:** variación relativa de cada métrica respecto de la línea base.
4. **Umbrales** (propios de este trabajo, inspirados en el esquema pasa / advierte / falla de Peltonen et al.):

| Variación de profundidad o de compuertas de dos qubits | Resultado del job |
|---|---|
| ≤ +10 % | Pasa |
| > +10 % y ≤ +25 % | Pasa con advertencia (anotación en GitHub y en el panel) |
| > +25 % | Falla |

5. **Dónde corre:** en cada commit contra los perfiles FakeBackend (detecta cambios de software) y semanalmente contra la configuración real de los equipos (detecta cambios de calibración, sin gastar cuota).
6. El histórico se guarda como artefacto del pipeline y el panel muestra la serie temporal.

## Consecuencias

- Una actualización de dependencias que empeore el circuito se detecta antes de gastar cuota.
- Los umbrales son una decisión de ingeniería sin validación estadística previa; se revisarán con el histórico (fase 6).

## Referencias

- J. Peltonen, O. Kinanen y V. Stirbu, "Catching transpilation drift with a CI/CD workflow in quantum software development," arXiv:2608.08248, 2026.
