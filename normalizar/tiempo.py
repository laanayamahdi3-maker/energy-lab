"""Convierte las previsiones de Open-Meteo (Previous Runs) al esquema de previsiones.

Open-Meteo no dice a qué hora se emitió cada previsión. «previous_day2» garantiza que
se conocía 48 horas antes, así que se toma la última emisión del modelo (00, 06, 12 o
18 UTC) anterior a ese momento y se marca como «inferida». Tarda entre 4 y 6 horas en
publicarse; se cuentan 6.
"""

import hashlib
import json
from datetime import datetime, time, timedelta

from comun.esquema import ErrorDatos, FicheroVacio, Prevision, sin_duplicados
from comun.horas import UTC, ZONA
from fuentes.tiempo import MODELO, PUNTOS

HORIZONTE = timedelta(hours=48)
RETRASO = timedelta(hours=6)
# nombre en Open-Meteo: (variable, unidad allí, unidad aquí, a qué momento se refiere)
VARIABLES = {
    "wind_speed_100m_previous_day2": ("viento_100m", "km/h", "km/h", "instante"),
    "shortwave_radiation_previous_day2": ("radiacion_solar", "W/m²", "W/m2", "media de la hora anterior"),
}


def cierre_mercado(momento, agregacion):
    """Cuándo cerró el mercado diario que vendía esa hora: las 12:00 del día anterior en Madrid."""
    if agregacion != "instante":
        momento -= timedelta(hours=1)
    dia = momento.astimezone(ZONA).date() - timedelta(days=1)
    return datetime.combine(dia, time(12), tzinfo=ZONA).astimezone(UTC)


def leer(_nombre, contenido):
    huella, filas = hashlib.sha256(contenido).hexdigest(), []
    try:
        lugares = json.loads(contenido)
        if len(lugares) != len(PUNTOS):
            raise ErrorDatos(f"se esperaban {len(PUNTOS)} puntos")
        for punto, lugar in zip(PUNTOS, lugares):
            if lugar["utc_offset_seconds"] != 0:
                raise ErrorDatos("las horas no están en UTC")
            horas = [datetime.fromisoformat(t).replace(tzinfo=UTC) for t in lugar["hourly"]["time"]]
            for nombre, (variable, original, unidad, agregacion) in VARIABLES.items():
                if lugar["hourly_units"][nombre] != original:
                    raise ErrorDatos(f"unidad inesperada en {nombre}")
                for valido, valor in zip(horas, lugar["hourly"][nombre], strict=True):
                    if valor is None:
                        continue
                    limite = valido - HORIZONTE
                    emision = limite.replace(hour=limite.hour // 6 * 6, minute=0)
                    apto = "sí" if emision + RETRASO <= cierre_mercado(valido, agregacion) else "no"
                    filas.append(Prevision(valido, agregacion, emision, "inferida", emision + RETRASO, 48, MODELO, punto,
                                           variable, float(valor), unidad, apto, "Open-Meteo", huella))
    except ErrorDatos:
        raise
    except (ValueError, KeyError, TypeError) as e:
        raise ErrorDatos(f"respuesta de Open-Meteo no reconocida: {type(e).__name__}") from e
    if not filas:
        raise FicheroVacio("tramo sin ninguna previsión")
    return sin_duplicados(filas)
