# ADR-0003: Tres escalas y política de ejecución por evento de Git

- **Estado:** Aceptado
- **Fecha:** 2026-12-12
- **Fase del cap. 4:** 4.3.5.3 Especificación de políticas (operaciones)
- **Requisitos relacionados:** RNF-02, RNF-03, RNF-05

## Contexto

La instancia IBM Quantum del proyecto ("unsa-quantum", plan Open, región us-east) asigna 10 minutos de uso de QPU por ciclo de 28 días (10 RU según el panel de IBM). Sus equipos son ibm_fez, ibm_kingston e ibm_marrakesh (Heron r2, 156 qubits). Si cada commit ejecutara en hardware real, la cuota se agotaría en pocos días.

El capítulo 4 (4.3.5.3) propone definir políticas que fijen la calidad de servicio y sus costos. Aquí el costo principal es el tiempo de QPU.

## Decisión

| Evento de Git | Escala | Backend | Propósito | Uso de QPU |
|---|---|---|---|---|
| `push` / `pull_request` | CI (5 nodos) | Simulador ideal (Aer, sin ruido) | Pruebas funcionales y estadísticas; comparación exacta con fuerza bruta | 0 |
| `push` / `pull_request` | Demo (10 nodos) | Simulador con modelo de ruido de un FakeBackend Heron | Demostración realista y selección de backend sobre perfiles de calibración | 0 |
| Tag `v*` (release) | Release (18 nodos) | Hardware IBM real elegido por el selector (ADR-0004) | Validación final en QPU | Limitada por la política |
| Programado (semanal) | Release (18 nodos) | Solo transpilación contra la configuración real de los 3 equipos | Monitoreo de calibración y deriva (ADR-0007) | 0 |

Política de cuota (se codifica en `config/politicas.yaml` en la fase 5 y la verifica el pipeline antes de enviar trabajos):

- Máximo de trabajos a QPU por release: 2 (circuito QAOA y calibración de M3).
- Máximo de *shots* por circuito: 4 000.
- Tope estimado por release: 60 s de QPU. Si la estimación supera el tope, el job falla antes de enviar.
- El job de hardware solo corre si los *secrets* `IBM_QUANTUM_TOKEN` e `IBM_QUANTUM_INSTANCE` existen; en *forks* y PR externos se omite.
- Se puede lanzar a mano (`workflow_dispatch`) con confirmación explícita.

## Alternativas consideradas

- **Hardware en cada merge a `main`:** más evidencia, pero con 10 min/ciclo deja muy poco margen.
- **Solo simulador:** no validaría el ciclo completo (selección real, ejecución en cola, mitigación con calibración real).

## Consecuencias

- Cada commit tiene evidencia verificable sin gastar cuota.
- Los resultados en hardware son pocos (uno por release); el informe lo declara como limitación de muestra.
- Los topes son configurables, pero cambiarlos queda registrado en Git.

## Trazabilidad

Workflows previstos: `.github/workflows/ci.yml` (push/PR), `release.yml` (tag), `monitor.yml` (programado), fase 5.
