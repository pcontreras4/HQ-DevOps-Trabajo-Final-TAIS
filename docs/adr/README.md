# Registro de decisiones de arquitectura (ADR)

Cada decisión que condiciona el diseño queda en un archivo inmutable con el formato de Nygard (2011): contexto, decisión, alternativas, consecuencias y trazabilidad. Una decisión no se edita: si cambia, se escribe un ADR nuevo que la reemplaza y el antiguo pasa a estado "Reemplazado por ADR-XXXX".

Cada ADR indica la fase del ciclo de vida del capítulo 4 (Weder et al., 2022) a la que responde, para que la matriz de [trazabilidad](../03_trazabilidad_cap4_devops.md) pueda enlazarla.

| ADR | Título | Fase del cap. 4 | Estado |
|---|---|---|---|
| [0001](0001-algoritmo-hibrido-qaoa.md) | Resolver la asignación de canales con QAOA (algoritmo híbrido variacional) | 4.3.2.2 y 4.3.4.1 División clásico-cuántica | Aceptado |
| [0002](0002-modelo-de-interferencia.md) | Modelo de interferencia y caso de estudio sintético en Miraflores | 4.3.2.1 Requisitos y 4.3.4.4 Enriquecimiento | Aceptado |
| [0003](0003-escalas-y-politica-de-ejecucion.md) | Tres escalas y política de ejecución por evento de Git | 4.3.5.3 Especificación de políticas | Aceptado |
| [0004](0004-seleccion-de-backend.md) | Selección de backend al estilo NISQ Analyzer | 4.3.4.5 Selección de hardware | Aceptado |
| [0005](0005-mitigacion-de-lectura.md) | Mitigación de errores de lectura con M3 | 4.3.4.8 Mitigación de errores | Aceptado |
| [0006](0006-optimizacion-de-parametros.md) | Optimizar parámetros en simulador y muestrear en hardware | 4.3.4.7 Ejecución | Aceptado |
| [0007](0007-deriva-de-transpilacion.md) | Vigilar la deriva de transpilación con línea base y umbrales | 4.3.4.6 Optimización y compilación, 4.3.5.5 Observabilidad | Aceptado |
| [0008](0008-arquitectura-y-orquestacion.md) | Arquitectura: núcleo Python, API REST en Docker, panel web y GitHub Actions | 4.3.2.3 Arquitectura y diseño, 4.3.3 Workflow, 4.3.5.1 Topología | Aceptado |
