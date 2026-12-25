"""Descarga previsiones del tiempo pasadas (Open-Meteo, Previous Runs).

Se pide lo previsto 2 días antes: la previsión de 1 día antes puede ser posterior
al cierre del mercado diario (las 12:00 del día anterior).

Aparte, cada día se guarda la previsión del momento, con su emisión y la hora real de descarga.
"""

import json
from datetime import datetime, timezone

from fuentes.descarga import Respuesta, pedir

URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
MODELO = "ecmwf_ifs025"
VARIABLES = ("wind_speed_100m_previous_day2", "shortwave_radiation_previous_day2")
# Zonas con mucha eólica (las 6 primeras) y con mucha solar (las 4 últimas)
PUNTOS = {
    "Galicia": (43.1, -8.2), "Burgos": (42.3, -4.0), "Zaragoza": (41.7, -1.5), "Albacete": (39.0, -1.9),
    "Cádiz": (36.2, -5.6), "Zamora": (41.0, -5.5), "Badajoz": (38.9, -6.6), "Ciudad Real": (39.0, -3.9),
    "Sevilla": (37.4, -5.9), "Murcia": (38.0, -1.1),
}


def _parametros(variables, **periodo):
    return {
        "latitude": ",".join(str(p[0]) for p in PUNTOS.values()),
        "longitude": ",".join(str(p[1]) for p in PUNTOS.values()),
        "models": MODELO, "hourly": ",".join(variables), "timezone": "GMT", **periodo,
    }


def peticion(desde, hasta):
    return URL, _parametros(VARIABLES, start_date=desde.isoformat(), end_date=hasta.isoformat())


def descargar(desde, hasta):
    return pedir(*peticion(desde, hasta))


# --- Previsión del momento --------------------------------------------------

URL_AHORA = "https://api.open-meteo.com/v1/forecast"
URL_EMISION = f"https://api.open-meteo.com/data/{MODELO}/static/meta.json"
VARIABLES_AHORA = ("wind_speed_100m", "shortwave_radiation")
DIAS_AHORA = 4  # se guardan 4 días; al formato común pasan solo hoy y mañana


def peticion_ahora():
    return URL_AHORA, _parametros(VARIABLES_AHORA, forecast_days=DIAS_AHORA)


def _emision(pedir):
    """(emisión de la última previsión publicada, Respuesta)."""
    r = pedir(URL_EMISION)
    if r.estado != "ok":
        return None, Respuesta("error", detalle=f"sin fecha de emisión: {r.detalle or r.estado}")
    try:
        return datetime.fromtimestamp(json.loads(r.contenido)["last_run_initialisation_time"], timezone.utc), r
    except (ValueError, KeyError, TypeError):
        return None, Respuesta("error", detalle="fecha de emisión no reconocida")


def descargar_ahora(conocidas=(), pedir=pedir, reloj=lambda: datetime.now(timezone.utc)):
    """(clave, nombre, Respuesta, metadatos). La clave es la emisión: si ya se conoce, no se pide otra vez.

    La emisión se consulta antes y después: si cambia por medio, no se sabe de cuál es la previsión.
    """
    antes, meta = _emision(pedir)
    if antes is None:
        return "", "", meta, b""
    clave = f"{antes:%Y-%m-%dT%HZ}"
    if clave in conocidas:
        return clave, "", Respuesta("repetida"), b""
    r = pedir(*peticion_ahora())
    if r.estado != "ok":
        return clave, "", Respuesta("error", detalle=r.detalle or r.estado), b""
    momento = reloj()
    if _emision(pedir)[0] != antes:
        return clave, "", Respuesta("error", detalle="salió otra emisión durante la descarga"), b""
    return clave, f"{antes:%Y%m%dT%H%MZ}_descarga_{momento:%Y%m%dT%H%M%SZ}.json", r, meta.contenido
