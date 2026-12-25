# Energy Lab

Laboratorio para aprender sobre el mercado eléctrico español con datos públicos: conseguir un historial fiable, analizarlo y probar ideas con simulaciones. No usa dinero real, no da recomendaciones de inversión y no tiene fines comerciales.

## Estado

| Paso de la fase 0 | Estado |
|---|---|
| 1. Base: esquema temporal y tests | Hecho |
| 2. Prueba por fuente y [matriz de cobertura](docs/cobertura.md) | Hecho |
| 3. [Originales, manifiesto y normalización](docs/almacen.md) | Hecho |
| 4. Historial completo desde enero de 2024 | OMIE, gas y previsiones, hechos; Red Eléctrica, en espera |
| 5. [Actualización diaria y revisión mensual](docs/actualizacion.md) | En prueba: debe funcionar tres días seguidos sin ayuda |
| 6. Página de estado de los datos | Pendiente |

GitHub actualiza los datos cada día. El historial está en `datos/` y empieza en enero de 2024. Qué días faltan se ve en la [matriz de cobertura](docs/cobertura.md).

## Qué hay en cada carpeta

| Carpeta | Para qué sirve |
|---|---|
| `comun/horas.py` | Convierte «día y periodo» en un intervalo exacto en UTC. |
| `comun/esquema.py` | El formato común de los datos y sus reglas. |
| `comun/almacen.py` | Guarda los originales, el manifiesto y los cambios. |
| `normalizar/` | Pasa los ficheros de cada fuente al formato común. |
| `catalogo.py` | Qué fuentes hay y dónde se guarda cada una. |
| `datos/` | Los datos publicados: [cómo se guardan](docs/almacen.md). |
| `fuentes/` | Descarga de cada fuente: OMIE, Red Eléctrica, MIBGAS y Open-Meteo. |
| `comprobar/` | Qué días se prueban y cómo se decide el estado de cada uno. |
| `historial.py` | Descarga el historial completo. Se puede cortar y repetir. |
| `actualizar.py` | Pone al día los datos y detecta correcciones. |
| `descargar_muestra.py` | Descarga la muestra en `privado/`, que no se sube a GitHub. |
| `procesar_muestra.py` | Guarda esa muestra en `datos/` y la convierte al formato común. |
| `cobertura.py` | Crea la matriz de cobertura del historial. |
| `tests/` | Pruebas automáticas, con ficheros de muestra y sin internet. |
| `docs/` | Esquema temporal, hallazgos, decisiones, fuentes y licencias. |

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

Precios de la electricidad: OMIE. Generación y demanda: Red Eléctrica. Gas: MIBGAS. Previsiones del tiempo: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0). Las condiciones de uso de cada fuente están en [docs/fuentes-y-licencias.md](docs/fuentes-y-licencias.md).
