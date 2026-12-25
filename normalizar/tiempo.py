"""Convierte las previsiones de Open-Meteo (Previous Runs) al esquema de previsiones.

Open-Meteo no dice a qué hora se emitió cada previsión. «previous_day2» garantiza que
se conocía 48 horas antes, así que se toma la última emisión del modelo (00, 06, 12 o
18 UTC) anterior a ese momento y se marca como «inferida». Tarda entre 4 y 6 horas en
publicarse; se cuentan 6.

En la previsión del momento no hay que suponer nada: la emisión la da Open-Meteo y la
disponibilidad es la hora de descarga. Las dos van en el nombre del fichero.
"""

import hashlib
import json
import re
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


VARIABLES_AHORA = {n.removesuffix("_previous_day2"): v for n, v in VARIABLES.items()}
DIAS_AHORA = 2


def cierre_mercado(momento, agregacion):
    """Cuándo cerró el mercado diario que vendía esa hora: las 12:00 del día anterior en Madrid."""
    if agregacion != "instante":
        momento -= timedelta(hours=1)
    dia = momento.astimezone(ZONA).date() - timedelta(days=1)
    return datetime.combine(dia, time(12), tzinfo=ZONA).astimezone(UTC)


def leer(_nombre, contenido):
    """Previous Runs: lo previsto 2 días antes."""
    def crear(valido, agregacion):
        limite = valido - HORIZONTE
        emision = limite.replace(hour=limite.hour // 6 * 6, minute=0)
        return emision, "inferida", emision + RETRASO, 48
    return _leer(contenido, VARIABLES, crear)


def leer_ahora(nombre, contenido):
    """Previsión del momento. Las horas que ya habían pasado al descargarla no son previsión y se omiten."""
    partes = re.fullmatch(r"(\d{8}T\d{4})Z_descarga_(\d{8}T\d{6})Z\.json", nombre)
    if not partes:
        raise ErrorDatos(f"nombre de previsión no reconocido: {nombre}")
    emision = datetime.strptime(partes[1], "%Y%m%dT%H%M").replace(tzinfo=UTC)
    descarga = datetime.strptime(partes[2], "%Y%m%dT%H%M%S").replace(tzinfo=UTC)
    descarga = (descarga + timedelta(seconds=59)).replace(second=0)  # al minuto siguiente: nunca antes de tenerla
    fin = datetime.combine(descarga.date() + timedelta(days=DIAS_AHORA), time(0), tzinfo=UTC)

    def crear(valido, agregacion):
        desde = valido if agregacion == "instante" else valido - timedelta(hours=1)
        if desde <= descarga or valido >= fin:
            return None
        return emision, "real", descarga, int((valido - emision).total_seconds() // 3600)
    return _leer(contenido, VARIABLES_AHORA, crear)


def _leer(contenido, variables, crear):
    huella, filas = hashlib.sha256(contenido).hexdigest(), []
    try:
        lugares = json.loads(contenido)
        if len(lugares) != len(PUNTOS):
            raise ErrorDatos(f"se esperaban {len(PUNTOS)} puntos")
        for punto, lugar in zip(PUNTOS, lugares):
            if lugar["utc_offset_seconds"] != 0:
                raise ErrorDatos("las horas no están en UTC")
            horas = [datetime.fromisoformat(t).replace(tzinfo=UTC) for t in lugar["hourly"]["time"]]
            for nombre, (variable, original, unidad, agregacion) in variables.items():
                if lugar["hourly_units"][nombre] != original:
                    raise ErrorDatos(f"unidad inesperada en {nombre}")
                for valido, valor in zip(horas, lugar["hourly"][nombre], strict=True):
                    if valor is None:
                        continue
                    datos = crear(valido, agregacion)
                    if datos is None:
                        continue
                    emision, tipo, disponible, horizonte = datos
                    apto = "sí" if disponible <= cierre_mercado(valido, agregacion) else "no"
                    filas.append(Prevision(valido, agregacion, emision, tipo, disponible, horizonte, MODELO, punto,
                                           variable, float(valor), unidad, apto, "Open-Meteo", huella))
    except ErrorDatos:
        raise
    except (ValueError, KeyError, TypeError) as e:
        raise ErrorDatos(f"respuesta de Open-Meteo no reconocida: {type(e).__name__}") from e
    if not filas:
        raise FicheroVacio("tramo sin ninguna previsión")
    return sin_duplicados(filas)
