# Cómo se actualizan los datos

La tarea [Actualizar datos](../.github/workflows/actualizar.yml) se ejecuta sola en GitHub:

| Fuente | Cada día | El día 2 de cada mes |
|---|---|---|
| OMIE | Lo que falta y los últimos 10 días | Todo desde enero de 2024 |
| MIBGAS | El año en curso; en enero, también el anterior | Todos los años |
| Open-Meteo, 2 días antes | Los últimos días | Igual: una previsión emitida no se reescribe |
| Open-Meteo, previsión del momento | La última emisión | La última emisión |
| Red Eléctrica | En espera de que aclaren las condiciones | En espera |

La diaria sale a las 08:52 UTC (las 9:52 en invierno y las 10:52 en verano). GitHub puede retrasarla. Si la previsión se descarga después de las 12:00, queda marcada como no apta para backtesting.

## Qué hace

1. Descarga y compara con lo guardado. Si es igual, no toca nada.
2. Si es distinto, guarda el fichero nuevo junto al anterior y anota en `datos/cambios/` cada valor corregido.
3. Rechaza lo que no se entiende o trae menos datos, y conserva lo bueno.
4. Rehace la [matriz de cobertura](cobertura.md) y pasa los tests.
5. Solo si los tests pasan, guarda los cambios en el repositorio.

## Si aparece una cruz roja en Actions

- **Falla «Avisar si hubo problemas»:** alguna descarga no llegó o un fichero era raro. Lo demás está guardado. Lo de OMIE, el gas y la previsión de 2 días antes se vuelve a pedir al día siguiente. La previsión del momento no se puede recuperar: ese día queda como «error de descarga».
- **Falla «Comprobar los datos antes de guardarlos»:** no se ha guardado nada. Hay que mirar el motivo.

El límite gratuito de Open-Meteo se comparte entre quienes usan la misma dirección de internet, así que algún fallo suelto es normal.

## Ejecutarla a mano

En GitHub: pestaña **Actions** → **Actualizar datos** → **Run workflow**. La casilla «Revisar todo el historial» hace la revisión mensual.
