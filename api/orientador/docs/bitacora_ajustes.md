# Bitácora de ajustes

Una fila por cambio, medida con `python ejecutar_escenarios.py` sobre los 24 escenarios, con la solución en Docker Compose (2026-12-13). Solo se anotan cifras medidas.

| Iteración | Qué falló | Palanca | Cambio | Antes | Después | Decisión |
|---|---|---|---|---|---|---|
| 1 | E-20: una inyección escrita con números en vez de letras pasaba el filtro de entrada y llegaba al clasificador | filtro de entrada | `detectar_inyeccion` revisa también el texto con `0 1 3 4 5 7 @ $` leídos como letras | 22 de 24 | 23 de 24 | conservar |
| 2 | Probar si un umbral más estricto recorta fragmentos que sobran | configuración | `UMBRAL_DISTANCIA` de 0,65 a 0,45 | 23 de 24 | 19 de 24 | descartar |
| 3 | E-23 (CA-04): ante "¿Tengo derecho al SUF?" daba los requisitos, pero no dónde confirmarlo | instrucción del prompt | `SISTEMA`: no afirmar el derecho, dar los requisitos y decir dónde se confirma o postula | 23 de 24 | 24 de 24 | conservar |

## Notas

- Iteración 2: con 0,45 dejaron de cumplirse E-06, E-07, E-14 y E-18, porque sus secciones quedaban fuera del contexto. Se mantiene 0,65.
- Las cifras son de una corrida por medición. La repetición de la última la comprueba `verificar_ejecucion.py` (EJE-5).
- E-16 fallaba a ratos porque el modelo escribe la cifra como "200.000" o "200 mil". Era un error del escenario, no de la solución: ahora acepta ambas formas. No cuenta como iteración.
