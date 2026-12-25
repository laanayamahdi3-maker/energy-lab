# Cómo se guardan los datos

| Carpeta | Qué contiene |
|---|---|
| `datos/originales/` | Los ficheros tal como se descargaron. No se modifican nunca. |
| `datos/manifiesto/` | Una línea por fichero: de dónde salió, cuándo, su tamaño y su huella SHA-256. |
| `datos/normalizados/` | Los mismos datos en el formato común. Se puede borrar y volver a crear. |
| `datos/cambios/` | Valores que una fuente corrigió: el de antes y el de ahora. Aparece con la primera corrección. |
| `datos/cobertura/` | La matriz de cobertura. |

Los datos de Red Eléctrica siguen la misma estructura en `privado/datos/`, que no se sube a GitHub.

## Reglas

- **Repetible:** procesar dos veces lo mismo no cambia ningún fichero. Rehacer los normalizados desde cero da ficheros idénticos.
- **Correcciones:** el fichero nuevo se guarda junto al anterior y manda el último. Cada valor que cambia se anota en `cambios/`.
- **Rechazos:** no sustituye al bueno un fichero que no se entiende, que trae menos datos o que es una versión anterior. Queda anotado en el manifiesto como «rechazado».
- **Vacíos:** un fichero que la fuente publicó sin datos se guarda y se marca «vacío».
- **Originales protegidos:** si alguien modifica un original, su huella deja de coincidir y el proceso se detiene.

## Casos especiales

- **Gas:** se guarda un Excel completo al mes, como respaldo. Los datos salen de `indices_AAAA.csv`, una copia literal de la hoja que usamos.
- **Mercado continuo:** si máximo, mínimo y medio son 0 a la vez, no hubo negociación y no se crea ninguna fila.
- **Red Eléctrica:** si una tecnología no aparece un día, no se crea ninguna fila. Equivale a cero, porque el total coincide con la suma del resto.

## Previsiones del tiempo

Hay dos clases, guardadas por separado:

- `tiempo`: lo que se preveía 2 días antes, desde marzo de 2024. La hora de emisión es inferida.
- `pronostico`: la previsión del momento, guardada cada día desde el 25 de diciembre de 2026. La emisión es la real y la disponibilidad es la hora de descarga. El original trae 4 días; al formato común pasan hoy y mañana.

Las dos tienen su propio formato, con lo que se preveía y desde cuándo se sabía:

| Campo | Significado |
|---|---|
| `valido_utc` | Hora que se predice |
| `agregacion` | `instante` (viento) o `media de la hora anterior` (radiación) |
| `emision_utc`, `emision_tipo` | Cuándo se hizo la previsión. `inferida` en `tiempo`, porque Open-Meteo no lo dice, y `real` en `pronostico` |
| `disponible_utc` | Cuándo se pudo consultar: 6 horas después de la emisión en `tiempo`; la hora de descarga en `pronostico` |
| `horizonte_h` | Con cuánta antelación, en horas |
| `modelo`, `punto`, `variable`, `valor`, `unidad` | Qué se predice, dónde y cuánto |
| `apto_backtesting` | `sí` si estaba disponible antes de cerrar el mercado diario (las 12:00 del día anterior) |
| `fuente`, `original_sha256` | De dónde sale |
