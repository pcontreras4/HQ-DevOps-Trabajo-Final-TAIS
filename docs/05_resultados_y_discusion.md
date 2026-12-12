# 5. Resultados y discusión

**Fases del cap. 4:** 4.3.2.8 Análisis y 4.3.3.6 Análisis del workflow. Cada cifra de este documento sale de una evidencia JSON con SHA del commit y enlace a la ejecución del pipeline (RNF-05). Las evidencias de release están versionadas en `evidencias/release/` y adjuntas a la Release de GitHub. Las de cada commit son artefactos del workflow `ci`.

## 5.1 Ejecuciones del pipeline

| Fecha (UTC) | Commit | Workflow | Resultado | Enlace |
|---|---|---|---|---|
| 2026-12-12 | cf1fe39 (hoy 691ab36)¹ | ci | 5 de 7 jobs en verde; fallan la prueba de humo de Docker y Pages | [run 48953131236](https://github.com/pcontreras4/HQ-DevOps-Trabajo-Final-TAIS/actions/runs/48953131236) |
| 2026-12-12 | 6e1343c (hoy 7d790a4)¹ | ci | 6 de 7 jobs en verde; Pages pendiente de activarse en el repositorio | [run 48954041748](https://github.com/pcontreras4/HQ-DevOps-Trabajo-Final-TAIS/actions/runs/48954041748) |
| 2026-12-12 | 7d790a4 | ci | 7 de 7 jobs en verde, panel publicado en GitHub Pages | [run 48985738383](https://github.com/pcontreras4/HQ-DevOps-Trabajo-Final-TAIS/actions/runs/48985738383) |
| 2026-12-12 | v0.5.0 | release | 4 de 4 jobs en verde: suite, hardware ibm_kingston, ensayo con ruido, Release | [run 48989857960](https://github.com/pcontreras4/HQ-DevOps-Trabajo-Final-TAIS/actions/runs/48989857960) · [Release v0.5.0](https://github.com/pcontreras4/HQ-DevOps-Trabajo-Final-TAIS/releases/tag/v0.5.0) |

¹ Después se reescribió el historial para corregir la autoría de los commits. El contenido es el mismo, y los runs enlazados conservan el SHA original. El workflow `release` agrega su propio commit con las evidencias (6552c19, autor `github-actions[bot]`).

### Un defecto detectado por el propio pipeline

En el primer push, las 79 pruebas rápidas pasaron, pero el job de Docker falló. La causa: `docker-compose.yml` montaba `./evidencias` del host, un directorio cuyo dueño es el usuario del runner, mientras que el contenedor corre como usuario sin privilegios (uid 10001). Al ejecutar `POST /api/ejecuciones` la API respondía 500 (`PermissionError: '/app/evidencias/api'`). Las pruebas unitarias no podían verlo porque ocurre solo al combinar imagen, compose y sistema de archivos del host. Se corrigió con un volumen con nombre (commit 6e1343c, hoy 7d790a4) y el pipeline siguiente pasó.

El caso ilustra la fase de despliegue del capítulo (4.3.2.6 y 4.3.5.4) y el argumento de Weder et al. (2021): la orquestación del aprovisionamiento tiene defectos propios, distintos de los del algoritmo, y necesita su propia verificación automatizada.

## 5.2 Calidad de la solución por escala

*Approximation ratio* (AR) = ⟨C⟩ / C_max, con C_max calculado por fuerza bruta. Con 4 000 shots, el error estándar del AR muestreado en simulador ideal es 0,0023 (5 nodos), 0,0017 (10) y 0,0014 (18).

| Escala | Backend | AR exacto (vector de estado) | AR muestreado sin mitigar | AR mitigado (M3) | Mejor muestra / óptimo |
|---|---|---|---|---|---|
| CI (5) | Aer ideal | 0,8706 | 0,8680 | — | 1,000 |
| Demo (10) | fake_marrakesh (ruido) | 0,8559 | 0,8385 | 0,8428 | 1,000 |
| Release (18), ensayo | fake_kingston (ruido) | 0,8247 | 0,8084 | 0,8084 | 0,9993 |
| Release (18) | ibm_kingston (hardware real) | 0,8247 | 0,7998 | 0,7998 | 0,9996 |

Referencia de azar: una asignación uniforme da AR = (W/2) / C_max, es decir 0,665 (5 nodos), 0,630 (10) y 0,614 (18). QAOA p = 1 supera al azar entre 0,20 y 0,23 en las tres escalas, y en hardware real por 0,19.

### Ejecución en hardware (v0.5.0)

| Dato | Valor | Etapa |
|---|---|---|
| Archivo | `evidencias/release/20261212T151306Z_release_ibm_kingston.json` | — |
| Job IBM | `dcem9blorb1c738u4ivg`, 4 000 shots, 6,6 s de reloj | E7 |
| Candidatos | ibm_kingston ESP 0,731 (prof. 150, 96 2q, d_max 2 499); ibm_fez 0,635 (146, 96, 1 416); ibm_marrakesh 0,534 (150, 96, 1 797); cola 0 en los tres | E4 |
| AR ideal / ruido simulado / hardware | 0,8247 / 0,8084 / 0,7998 | E8 |
| Hardware respecto del ideal | 97,0 % | E8 |
| Efecto de M3 | +0,00001 | E8 |
| Mejor muestra | `010110011100100100`, corte 2,673 de 2,674 (99,96 %) | E8 |
| P(óptimo) | ideal 0,00048 (≈ 1,9 apariciones esperadas en 4 000 shots); observado 0 | E8 |
| Fidelidad de Hellinger con el ideal | 0,078 (sin y con M3); 3 820 cadenas distintas | E8 |
| Tiempo de QPU | no informado por el SDK (`uso_qpu_s` = null); estimación previa de la política: 22 s | E7 |
| Deriva | `sin_linea_base` (primer uso de ibm_kingston) | E9 |

## 5.3 Lectura de los resultados

1. **Corrección.** En la escala CI la mejor asignación muestreada coincide con el óptimo exacto y la prueba χ² no rechaza que los conteos provengan de la distribución exacta del circuito (p = 0,49). Esto verifica de extremo a extremo el circuito, el transpilador y el muestreo (4.3.4.3).
2. **Efecto del ruido.** Con el modelo de ruido de los equipos Heron r2, el AR baja unas 0,017 en 10 qubits (93 de profundidad, 47 compuertas de dos qubits) y 0,016 en 18 qubits (146 de profundidad, 96 compuertas de dos qubits). La caída es moderada porque QAOA p = 1 es poco profundo; es la razón de ADR-0001.
3. **Mitigación de lectura.** M3 recupera 0,004 de AR en 10 qubits y nada apreciable en 18. Con 4 000 shots sobre 2^18 estados casi cada cadena aparece una vez (3 817 cadenas distintas), así que la corrección en el subespacio observado tiene poco margen. Es un hallazgo honesto: la mitigación de lectura escala en costo (Nation et al., 2021), pero su beneficio depende de la relación entre shots y espacio de estados.
4. **Hardware frente a simulación.** En AR, el equipo real quedó 0,009 por debajo del ensayo con el modelo de ruido del mismo equipo (0,7998 frente a 0,8084) y 0,025 por debajo del ideal. Es decir, FakeKingston predijo unos dos tercios de la pérdida observada. El resto se atribuye a dos diferencias: entre la calibración congelada del fake y la del día, y en la profundidad (150 frente a 146, con el mismo número de compuertas 2q). No haber visto el óptimo exacto no es una falla, porque con P = 0,00048 la probabilidad de no observarlo en 4 000 shots es e^(−1,9) ≈ 0,15. La mejor muestra quedó a 0,001 del óptimo.
5. **Selección de backend.** Los tres equipos comparten el mapa de acoplamiento *heavy-hex*, de modo que la transpilación da la misma estructura; la elección la decide la calibración (ESP). El ganador cambió con la escala (marrakesh para 5 y 10 qubits, kingston para 18), porque los qubits físicos asignados difieren. Esto respalda la tesis del NISQ Analyzer (Salm et al., 2020) y del capítulo (4.3.4.5): la selección debe depender del circuito y de la calibración vigente, no de una métrica global del equipo.
6. **Transferencia de parámetros.** Los (γ, β) óptimos son casi iguales en las tres escalas (γ ≈ 3,0–3,8; β ≈ 0,33), lo que respalda ADR-0006: optimizar en simulador y ejecutar en hardware solo el muestreo.

## 5.4 Amenazas a la validez

| Tipo | Amenaza | Mitigación |
|---|---|---|
| Interna | Una sola ejecución en hardware por release (muestra pequeña) | Se declara; las ejecuciones en simulador son reproducibles con semilla y se repiten en cada commit |
| Interna | La ESP supone errores independientes | Se usa solo para ordenar candidatos, no como predicción |
| Constructo | AR esperado frente a mejor muestra | Se reportan ambos |
| Externa | Caso sintético de 18 nodos, sin ventaja cuántica | Declarado en ADR-0001 y ADR-0002; el aporte es el ciclo de vida, no el algoritmo |
| Externa | Perfiles FakeBackend son instantáneas de calibración | El monitoreo semanal compara contra la calibración real |
| Interna | El SDK no devolvió el tiempo de QPU del job | Se reportan la estimación de la política y el tiempo de reloj; el consumo puede consultarse en IBM Quantum con el job id |
| Interna | La primera ejecución en hardware no tenía línea base de deriva para ibm_kingston | Se comparó a mano con la línea base de fake_kingston: profundidad 150 frente a 146 (+2,7 %), dentro del umbral de 10 %. Queda pendiente registrar esta ejecución como línea base de hardware |
| Conclusión | Umbrales de deriva (10 % / 25 %) sin calibración estadística | Se revisarán con el histórico de `monitoreo/` |

## 5.5 Cumplimiento de requisitos

| Requisito | Evidencia | Estado |
|---|---|---|
| RF-01, RF-03 | `test_caso.py` (tres oráculos independientes) | Cumple |
| RF-02 | Evidencias E8 en las tres escalas | Cumple |
| RF-04 | Tabla de candidatos E4 en cada evidencia | Cumple |
| RF-05 | AR sin mitigar y mitigado en demo y release | Cumple |
| RF-06 | `test_api.py`, prueba de humo de Docker en CI | Cumple |
| RF-07 | Panel con grafo, etapas ↔ cap. 4, selector, resultados y deriva | Cumple; publicado en https://pcontreras4.github.io/HQ-DevOps-Trabajo-Final-TAIS/ |
| RNF-01, 01b, 01c | Puertas de calidad del job "QAOA 5 nodos" | Cumple |
| RNF-02 | Guardia de cuota (`test_politica_bloquea_shots_excesivos`) | Cumple; el release usó 4 000 shots y 6,6 s de reloj (el SDK no informó los segundos de QPU) |
| RNF-03 | Workflow `ci` completo en unos 4 min | Cumple (≤ 15 min) |
| RNF-04 | Job de deriva de 18 qubits: pasa en fake; en hardware, `sin_linea_base` en la primera ejecución | Cumple en simulador; parcial en hardware hasta tener línea base |
| RNF-05 | Esquema JSON validado en cada ejecución | Cumple |
| RNF-06 | `generar_caso.py --verificar` y prueba de reproducibilidad | Cumple |
| RNF-07 | Escáner de secretos con control positivo; revisión de `env` de la imagen | Cumple |
| RNF-08 | `docker compose up` en la prueba de humo | Cumple |
