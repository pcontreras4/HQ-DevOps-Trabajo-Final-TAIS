# ADR-0002: Modelo de interferencia y caso de estudio sintético en Miraflores

- **Estado:** Aceptado
- **Fecha:** 2026-12-12
- **Fase del cap. 4:** 4.3.2.1 Análisis de requisitos y 4.3.4.4 Enriquecimiento del circuito (los datos del caso definen el hamiltoniano)
- **Requisitos relacionados:** RF-01, RNF-01, RNF-06

## Contexto

Se necesita un caso de estudio con datos realistas, reproducible y que cualquiera pueda verificar. No se dispone de datos reales de un operador, y usar datos reales tampoco sería deseable por confidencialidad.

## Decisión

1. **Sitios:** 18 sitios sintéticos en el distrito de Miraflores (Lima), ubicados junto a lugares públicos conocidos (Parque Kennedy, Larcomar, Huaca Pucllana, etc.). Las coordenadas están en `data/antenas_miraflores.csv`. **No son antenas reales.** La separación entre sitios vecinos (360 m a 690 m) es del orden de una red urbana de microceldas.
2. **Distancia:** haversine sobre WGS84, radio terrestre medio de 6 371 008,8 m.
3. **Aristas:** hay interferencia potencial entre i y j si d_ij ≤ R, con radio de coordinación R = 700 m.
4. **Peso:** potencia interferente relativa del modelo log-distancia (Rappaport, 2002):
   w_ij = min(1, (d_ref / d_ij)^n), con d_ref = 250 m y exponente urbano n = 3,0 (rango típico 2,7 a 3,5), redondeado a 3 decimales.
5. **Equivalencia con MaxCut:** si x_i ∈ {0, 1} es el canal de la antena i, la interferencia total es I(x) = Σ w_ij [x_i = x_j]. Como Σ w_ij [x_i = x_j] + Σ w_ij [x_i ≠ x_j] = W (peso total), minimizar I(x) es lo mismo que maximizar el corte C(x) = Σ w_ij [x_i ≠ x_j]. Interferencia mínima = W − corte máximo.
6. **Escalas anidadas:** los primeros 5, 10 y 18 sitios forman las escalas CI, demo y release (ADR-0003). El orden de los sitios se eligió para que cada prefijo sea un grafo conexo con R = 700 m; el generador lo comprueba y falla si no.
7. **Generación determinista:** `scripts/generar_caso.py` produce `data/` byte a byte e incluye el óptimo por fuerza bruta. `data/SHA256SUMS` permite comprobar la integridad. La opción `--verificar` se ejecuta en CI.

## Resultado del generador (versión inicial)

| Escala | Nodos | Aristas | Grado medio | Peso total W | Corte máximo | Interferencia mínima | Soluciones óptimas |
|---|---|---|---|---|---|---|---|
| CI | 5 | 7 | 2,8 | 1,059 | 0,796 | 0,263 | 1 (y su complementaria) |
| Demo | 10 | 15 | 3,0 | 2,073 | 1,646 | 0,427 | 1 (y su complementaria) |
| Release | 18 | 27 | 3,0 | 3,285 | 2,674 | 0,611 | 1 (y su complementaria) |

El óptimo es único salvo el intercambio A↔B, lo que facilita comprobar si QAOA lo encontró.

## Alternativas consideradas

- **Grafos aleatorios (Erdős–Rényi o regulares):** reproducibles, pero sin relación con un problema real.
- **Peso = 1/d o exp(−d/d0):** más simples, pero sin base física. El modelo log-distancia es el estándar de planificación radio.
- **Radio de 900 m:** grafo de 18 nodos con 39 aristas y grado máximo 8; aumenta mucho la profundidad del circuito transpilado. Con 700 m el grado máximo es 5.

## Consecuencias

- Los datos son verificables por terceros sin acceso a información privada.
- El modelo ignora relieve, potencia de cada antena y patrones de radiación. Es una simplificación declarada: el aporte del trabajo está en el pipeline, no en la planificación radio.
- Cambiar R, d_ref o n cambia el grafo y obliga a un ADR nuevo y a regenerar `data/`.

## Referencias

- T. S. Rappaport, *Wireless Communications: Principles and Practice*, 2.ª ed. Upper Saddle River, NJ: Prentice Hall, 2002, cap. 4.
