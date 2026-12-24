# Matriz de cobertura de la muestra

Prueba hecha el 2026-12-24. Los números son días. El detalle de cada día está en [muestra.csv](../datos/cobertura/muestra.csv).

Este fichero lo crea `cobertura.py`; no lo edites a mano.

| Fuente | Serie | Probados | Disponible | Incompleta | Vacía | Ausente | No publicada | Error de descarga |
|---|---|---|---|---|---|---|---|---|
| MIBGAS | Gas, precio medio diario | 1096 | 1089 | – | – | – | 7 | – |
| OMIE | Mercado continuo | 114 | 111 | – | – | – | 3 | – |
| OMIE | Mercado diario | 114 | 113 | – | – | – | 1 | – |
| OMIE | Subasta intradiaria 1 | 114 | 107 | – | 4 | – | 3 | – |
| OMIE | Subasta intradiaria 2 | 114 | 111 | – | – | – | 3 | – |
| OMIE | Subasta intradiaria 3 | 114 | 110 | – | 1 | – | 3 | – |
| OMIE | Subasta intradiaria 4 | 34 | 34 | – | – | – | – | – |
| OMIE | Subasta intradiaria 5 | 34 | 34 | – | – | – | – | – |
| OMIE | Subasta intradiaria 6 | 34 | 34 | – | – | – | – | – |
| Open-Meteo | Radiación solar, 2 días antes | 121 | 80 | 1 | – | 37 | – | 3 |
| Open-Meteo | Viento, 2 días antes | 121 | 80 | 1 | – | 37 | – | 3 |
| Red Eléctrica | Demanda | 217 | 209 | – | – | – | 8 | – |
| Red Eléctrica | Eólica | 217 | 209 | – | – | – | 8 | – |
| Red Eléctrica | Generación total | 217 | 209 | – | – | – | 8 | – |
| Red Eléctrica | Solar fotovoltaica | 217 | 209 | – | – | – | 8 | – |

## Días con incidencias

| Fuente | Serie | Estado | Días | Nota |
|---|---|---|---|---|
| MIBGAS | Gas, precio medio diario | no publicada | 2026-12-25 a 2026-12-31 |  |
| OMIE | Mercado continuo | no publicada | 2026-12-24 a 2026-12-26 |  |
| OMIE | Mercado diario | disponible, corregido | 2025-11-27 | versión 2: OMIE lo corrigió |
| OMIE | Mercado diario | disponible, corregido | 2025-10-30 | versión 3: OMIE lo corrigió |
| OMIE | Mercado diario | no publicada | 2026-12-26 |  |
| OMIE | Subasta intradiaria 1 | no publicada | 2026-12-24 a 2026-12-26 |  |
| OMIE | Subasta intradiaria 1 | vacía | 2024-06-14, 2025-10-08, 2025-10-15, 2025-10-27 | fichero publicado sin precios |
| OMIE | Subasta intradiaria 2 | no publicada | 2026-12-24 a 2026-12-26 |  |
| OMIE | Subasta intradiaria 3 | no publicada | 2026-12-24 a 2026-12-26 |  |
| OMIE | Subasta intradiaria 3 | vacía | 2025-03-18 | fichero publicado sin precios |
| Open-Meteo | Radiación solar, 2 días antes | ausente | 2024-01-01 a 2024-01-31, 2024-03-01 a 2024-03-06 |  |
| Open-Meteo | Radiación solar, 2 días antes | error de descarga | 2025-03-29 a 2025-03-31 | HTTP 429 |
| Open-Meteo | Radiación solar, 2 días antes | incompleta | 2024-03-07 | faltan 160 |
| Open-Meteo | Viento, 2 días antes | ausente | 2024-01-01 a 2024-01-31, 2024-03-01 a 2024-03-06 |  |
| Open-Meteo | Viento, 2 días antes | error de descarga | 2025-03-29 a 2025-03-31 | HTTP 429 |
| Open-Meteo | Viento, 2 días antes | incompleta | 2024-03-07 | faltan 180 |
| Red Eléctrica | Demanda | no publicada | 2026-12-24 a 2026-12-31 |  |
| Red Eléctrica | Eólica | no publicada | 2026-12-24 a 2026-12-31 |  |
| Red Eléctrica | Generación total | no publicada | 2026-12-24 a 2026-12-31 |  |
| Red Eléctrica | Solar fotovoltaica | no publicada | 2026-12-24 a 2026-12-31 |  |
