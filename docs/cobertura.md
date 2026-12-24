# Matriz de cobertura del historial

Desde el 2024-01-01 hasta el 2026-12-24; las previsiones, desde el 2024-03-01. Los números son días. El detalle de cada día está en [historial.csv](../datos/cobertura/historial.csv).

Red Eléctrica no está: sus datos no se publican hasta aclarar las condiciones. En la prueba de 7 meses estaban completos.

Este fichero lo crea `cobertura.py`; no lo edites a mano.

| Fuente | Serie | Días | Disponible | Incompleta | Vacía | Ausente | No publicada | Error de descarga |
|---|---|---|---|---|---|---|---|---|
| MIBGAS | Gas, precio medio diario | 1089 | 1089 | – | – | – | – | – |
| OMIE | Mercado continuo | 1089 | 1087 | – | – | 1 | 1 | – |
| OMIE | Mercado diario | 1089 | 1089 | – | – | – | – | – |
| OMIE | Subasta intradiaria 1 | 1089 | 1024 | – | 62 | 2 | 1 | – |
| OMIE | Subasta intradiaria 2 | 1089 | 1075 | – | 13 | – | 1 | – |
| OMIE | Subasta intradiaria 3 | 1089 | 1080 | – | 6 | 2 | 1 | – |
| OMIE | Subasta intradiaria 4 | 165 | 164 | – | 1 | – | – | – |
| OMIE | Subasta intradiaria 5 | 165 | 164 | – | 1 | – | – | – |
| OMIE | Subasta intradiaria 6 | 165 | 165 | – | – | – | – | – |
| Open-Meteo | Radiación solar, 2 días antes | 1028 | 598 | 1 | – | 6 | – | 423 |
| Open-Meteo | Viento, 2 días antes | 1028 | 598 | 1 | – | 6 | – | 423 |

## Días con incidencias

| Fuente | Serie | Estado | Días | Nota |
|---|---|---|---|---|
| OMIE | Mercado continuo | ausente | 2025-04-29 |  |
| OMIE | Mercado continuo | no publicada | 2026-12-24 |  |
| OMIE | Mercado diario | disponible, corregido | 2025-11-27 | versión 2: OMIE lo corrigió |
| OMIE | Mercado diario | disponible, corregido | 2025-10-30 | versión 3: OMIE lo corrigió |
| OMIE | Subasta intradiaria 1 | ausente | 2026-03-17, 2026-08-12 |  |
| OMIE | Subasta intradiaria 1 | no publicada | 2026-12-24 |  |
| OMIE | Subasta intradiaria 1 | vacía | 2024-06-14, 2024-07-08, 2024-07-25, 2024-08-29, 2024-10-17, 2024-10-30, 2024-11-07, 2024-12-10, 2025-02-01, 2025-04-20, 2025-04-29, 2025-06-03, 2025-07-04, 2025-07-13, 2025-07-16, 2025-07-24 a 2025-07-25, 2025-08-20, 2025-10-08, 2025-10-15, 2025-10-27, 2025-11-01, 2025-11-14, 2025-11-25, 2025-11-30, 2025-12-10, 2025-12-31, 2026-01-14 a 2026-01-16, 2026-01-20, 2026-03-20, 2026-04-01, 2026-04-16 a 2026-04-17, 2026-05-07, 2026-05-14, 2026-05-18, 2026-05-21, 2026-06-17, 2026-06-19, 2026-06-27, 2026-07-16, 2026-07-24, 2026-07-30, 2026-08-04 a 2026-08-05, 2026-08-07, 2026-08-09 a 2026-08-11, 2026-08-14, 2026-08-19, 2026-09-01, 2026-09-05, 2026-09-18, 2026-09-24, 2026-10-01, 2026-10-08, 2026-10-24, 2026-10-28, 2026-12-04 | fichero publicado sin precios |
| OMIE | Subasta intradiaria 2 | no publicada | 2026-12-24 |  |
| OMIE | Subasta intradiaria 2 | vacía | 2024-08-09, 2024-09-21 a 2024-09-22, 2024-10-19, 2025-02-04, 2025-04-29, 2025-05-03, 2025-05-17, 2025-07-16, 2026-04-16, 2026-04-22, 2026-08-18, 2026-08-27 | fichero publicado sin precios |
| OMIE | Subasta intradiaria 3 | ausente | 2024-07-03, 2024-07-19 |  |
| OMIE | Subasta intradiaria 3 | disponible, corregido | 2024-07-24 | versión 2: OMIE lo corrigió |
| OMIE | Subasta intradiaria 3 | no publicada | 2026-12-24 |  |
| OMIE | Subasta intradiaria 3 | vacía | 2024-06-25, 2025-01-22, 2025-03-18, 2025-04-29, 2026-04-01, 2026-04-22 | fichero publicado sin precios |
| OMIE | Subasta intradiaria 4 | vacía | 2024-05-11 | fichero publicado sin precios; versión 2: OMIE lo corrigió |
| OMIE | Subasta intradiaria 5 | vacía | 2024-05-11 | fichero publicado sin precios |
| OMIE | Subasta intradiaria 6 | disponible, corregido | 2024-04-05 | versión 3: OMIE lo corrigió |
| Open-Meteo | Radiación solar, 2 días antes | ausente | 2024-03-01 a 2024-03-06 |  |
| Open-Meteo | Radiación solar, 2 días antes | error de descarga | 2024-04-15 a 2024-04-30, 2024-06-01 a 2024-06-30, 2024-09-29 a 2024-09-30, 2024-11-15 a 2024-11-28, 2024-12-01 a 2024-12-28, 2025-01-15 a 2025-02-28, 2025-04-15 a 2025-04-30, 2025-05-15 a 2025-06-14, 2025-07-15 a 2025-08-28, 2025-09-15 a 2025-09-30, 2025-11-29 a 2025-11-30, 2025-12-15 a 2025-12-31, 2026-01-29 a 2026-03-28, 2026-04-01 a 2026-04-14, 2026-04-29 a 2026-04-30, 2026-05-29 a 2026-05-31, 2026-07-15 a 2026-08-14, 2026-08-29 a 2026-08-31, 2026-09-15 a 2026-09-30, 2026-10-29 a 2026-11-30 | HTTP 429 |
| Open-Meteo | Radiación solar, 2 días antes | incompleta | 2024-03-07 | faltan 160 |
| Open-Meteo | Viento, 2 días antes | ausente | 2024-03-01 a 2024-03-06 |  |
| Open-Meteo | Viento, 2 días antes | error de descarga | 2024-04-15 a 2024-04-30, 2024-06-01 a 2024-06-30, 2024-09-29 a 2024-09-30, 2024-11-15 a 2024-11-28, 2024-12-01 a 2024-12-28, 2025-01-15 a 2025-02-28, 2025-04-15 a 2025-04-30, 2025-05-15 a 2025-06-14, 2025-07-15 a 2025-08-28, 2025-09-15 a 2025-09-30, 2025-11-29 a 2025-11-30, 2025-12-15 a 2025-12-31, 2026-01-29 a 2026-03-28, 2026-04-01 a 2026-04-14, 2026-04-29 a 2026-04-30, 2026-05-29 a 2026-05-31, 2026-07-15 a 2026-08-14, 2026-08-29 a 2026-08-31, 2026-09-15 a 2026-09-30, 2026-10-29 a 2026-11-30 | HTTP 429 |
| Open-Meteo | Viento, 2 días antes | incompleta | 2024-03-07 | faltan 180 |
