"""Descarga previsiones del tiempo pasadas (Open-Meteo, Previous Runs).

Se pide lo previsto 2 días antes: la previsión de 1 día antes puede ser posterior
al cierre del mercado diario (las 12:00 del día anterior).
"""

from fuentes.descarga import pedir

URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
MODELO = "ecmwf_ifs025"
VARIABLES = ("wind_speed_100m_previous_day2", "shortwave_radiation_previous_day2")
# Zonas con mucha eólica (las 6 primeras) y con mucha solar (las 4 últimas)
PUNTOS = {
    "Galicia": (43.1, -8.2), "Burgos": (42.3, -4.0), "Zaragoza": (41.7, -1.5), "Albacete": (39.0, -1.9),
    "Cádiz": (36.2, -5.6), "Zamora": (41.0, -5.5), "Badajoz": (38.9, -6.6), "Ciudad Real": (39.0, -3.9),
    "Sevilla": (37.4, -5.9), "Murcia": (38.0, -1.1),
}


def peticion(desde, hasta):
    return URL, {
        "latitude": ",".join(str(p[0]) for p in PUNTOS.values()),
        "longitude": ",".join(str(p[1]) for p in PUNTOS.values()),
        "models": MODELO, "hourly": ",".join(VARIABLES), "timezone": "GMT",
        "start_date": desde.isoformat(), "end_date": hasta.isoformat(),
    }


def descargar(desde, hasta):
    return pedir(*peticion(desde, hasta))
