# Energy Lab

Laboratorio para aprender sobre el mercado eléctrico español con datos públicos: conseguir un historial fiable, analizarlo y probar ideas con simulaciones. No usa dinero real, no da recomendaciones de inversión y no tiene fines comerciales.

## Estado

| Paso de la fase 0 | Estado |
|---|---|
| 1. Base: esquema temporal y tests | Hecho |
| 2. Prueba por fuente y matriz de cobertura | Pendiente |
| 3. Originales, manifiesto y normalización | Pendiente |
| 4. Historial completo desde enero de 2024 | Pendiente |
| 5. Actualización diaria y revisión mensual | Pendiente |
| 6. Página de estado de los datos | Pendiente |

Todavía no se descarga nada automáticamente. Los únicos datos son 10 ficheros de OMIE que sirven de muestra para los tests.

## Qué hay en cada carpeta

| Carpeta | Para qué sirve |
|---|---|
| `comun/horas.py` | Convierte «día y periodo» en un intervalo exacto en UTC. |
| `comun/esquema.py` | El formato común de los datos y sus reglas. |
| `normalizar/omie.py` | Pasa los ficheros de precios de OMIE al formato común. |
| `tests/` | Pruebas automáticas, con ficheros de muestra y sin internet. |
| `docs/` | Esquema temporal, decisiones, fuentes y licencias. |

## Pasar los tests

En Codespaces, instala lo necesario (solo la primera vez):

```
pip install -r requirements.txt pytest
```

Y ejecuta las pruebas:

```
python -m pytest
```

Si todo va bien, la última línea dice `passed` en verde. GitHub también las ejecuta solo en cada cambio (pestaña **Actions**).

## Reglas del proyecto

- Los ficheros originales nunca se modifican.
- Un dato dudoso se rechaza; no se corrige a ojo.
- Para evaluar modelos solo valen previsiones que ya existían en ese momento.
- El repositorio es público: aquí no entran claves, contactos ni información privada.
- Es un proyecto independiente: no comparte código, datos ni tareas con ningún otro.

## Fuentes

Precios: OMIE. Las condiciones de uso de cada fuente están en [docs/fuentes-y-licencias.md](docs/fuentes-y-licencias.md).
