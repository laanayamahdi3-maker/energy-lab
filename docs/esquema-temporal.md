# Esquema temporal

Cada fila es un valor en un intervalo de tiempo. El inicio y el fin se guardan siempre en UTC, porque la hora local se repite en octubre y se salta una hora en marzo.

| Campo | Ejemplo | Significado |
|---|---|---|
| `inicio_utc` | `2025-10-01T10:15Z` | Inicio del periodo |
| `fin_utc` | `2025-10-01T10:30Z` | Fin del periodo, no incluido |
| `duracion_min` | `15` | Minutos que dura |
| `fecha_mercado` | `2025-10-01` | Día local de entrega |
| `periodo_original` | `50` | Número que usó la fuente |
| `mercado` | `diario` | `diario` o `intradiario`; se añadirán más |
| `sesion` | `0` | Número de subasta; 0 si no hay sesiones |
| `fecha_sesion` | `2025-10-01` | Día al que pertenece la subasta |
| `zona` | `ES` | `ES` o `PT` |
| `variable` | `precio` | Qué se mide |
| `valor` | `95.46` | Con punto decimal; puede ser negativo |
| `unidad` | `EUR/MWh` | Unidad del valor |
| `fuente` | `OMIE` | Quién lo publica |
| `original_sha256` | 64 caracteres | Huella del fichero exacto del que sale |

## Reglas

- **Clave única:** fuente, mercado, sesión, zona, variable, inicio y fecha de sesión. Una fila repetida igual se descarta y se cuenta; con otro valor, es un error.
- **Duración:** depende del mercado y de la fecha, no del número de líneas del fichero.
- **Sin inventar detalle:** un precio por hora se guarda como una hora, no como cuatro cuartos iguales.
- **Repetible:** las mismas filas producen siempre el mismo CSV. La hora de descarga no va aquí, sino en el futuro manifiesto.

## Dos precios para la misma hora

Hasta el 13 de junio de 2024, la 2.ª subasta intradiaria de cada día incluía también las 4 últimas horas del día anterior. Esas horas tienen, por tanto, dos precios de la «2.ª subasta», de dos días distintos. `fecha_sesion` los distingue.

## Paso de horas a cuartos de hora

| Mercado | Primer día de entrega con 15 minutos | Comprobado con |
|---|---|---|
| Diario | 1 de octubre de 2025 | Ficheros del 30 de septiembre (24 periodos) y del 1 de octubre (96) |
| Intradiario, subastas | 19 de marzo de 2025 | Ficheros del 18 (24 periodos) y del 19 de marzo (96) |

## Días especiales

| Día | Por horas | Por cuartos |
|---|---|---|
| Normal | 24 | 96 |
| Cambio de hora de marzo | 23 | 92 |
| Cambio de hora de octubre | 25 | 100 |

El día de gas va de las 06:00 a las 06:00 del día siguiente.
