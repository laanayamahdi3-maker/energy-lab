# Lo aprendido al probar las fuentes

Prueba del 24 de diciembre de 2026 con una muestra: enero de 2024, marzo y octubre de 2025, cambios de hora, cambios de formato y los últimos días. Al final está lo que añadió el historial completo.

## OMIE

- **Ficheros corregidos:** al corregir un día, OMIE retira la versión anterior. El 30 de octubre de 2025 solo existe la versión 3 y el 27 de noviembre, la 2. Hay que buscar varias versiones.
- **Subastas intradiarias:** había 6 al día hasta el 13 de junio de 2024; desde el 14 hay 3.
- **Horas del día anterior:** con el sistema de 6, la 2.ª subasta incluía también las 4 últimas horas del día anterior. Por eso el esquema tiene `fecha_sesion`.
- **Subastas vacías:** 5 ficheros de la muestra están publicados sin precios y no tienen versión corregida. Se marcan «vacía», no se rellenan. El fichero no explica el motivo.
- **Mercado continuo:** no existe el fichero del día en curso. El 23 de septiembre de 2026 desaparecieron las columnas de Marruecos, y los últimos ficheros usan otra codificación de texto.
- **Ceros del continuo:** un 0 a la vez en máximo, mínimo y medio se interpreta como «sin negociación». En la muestra solo ocurre en Portugal, nunca en España. Es una deducción nuestra; OMIE no lo explica en el fichero.

## Red Eléctrica

- Demanda y generación están completas en los 7 meses probados, hasta el 23 de diciembre de 2026.
- Una tecnología con poca producción puede no aparecer algunos días (carbón u «otras renovables»). La suma de las demás coincide con el total, así que esa ausencia equivale a cero.
- Los datos antiguos se revisan: marzo de 2024 se actualizó en enero de 2026. Hace falta la revisión mensual completa.

## MIBGAS

- El precio medio diario está completo del 1 de enero de 2024 al 24 de diciembre de 2026, sin repetidos.

## Open-Meteo

- La previsión de 2 días antes (`ecmwf_ifs025`) está completa en los 10 puntos probados desde el **8 de marzo de 2024**. En la muestra no hay nada de enero de 2024 ni del 1 al 6 de marzo; el 7 está incompleto.
- Los días anteriores quedan **no disponibles para backtesting**. No se sustituyen por el tiempo observado.
- El límite gratuito se comparte entre quienes salen a internet por la misma dirección. Varias peticiones fueron rechazadas (HTTP 429), así que el historial se descargará en tramos que se puedan reanudar.

## Lo que añadió el historial completo

- **Punto de miles:** en el mercado continuo, los precios de más de 1.000 €/MWh se escriben «4.841,69». Pasa en 7 días entre julio de 2025 y octubre de 2026. El lector los rechazó en vez de guardarlos mal, y ya los entiende.
- **Más subastas vacías:** 83 ficheros de subastas intradiarias están publicados sin precios, 62 de ellos de la 1.ª. Ninguno tiene una versión posterior.
- **Ficheros que no existen:** faltan 4 subastas (3 y 19 de julio de 2024, 17 de marzo y 12 de agosto de 2026) y el mercado continuo del 29 de abril de 2025, el día siguiente al apagón. No hay ninguna versión publicada.
- **Correcciones en el intradiario:** hay versiones 2 o 3 del 5 de abril, el 11 de mayo y el 24 de julio de 2024.
- **Mercado diario y gas:** no falta ningún día.
