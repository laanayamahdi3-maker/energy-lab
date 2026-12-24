"""Descarga generación y demanda peninsulares de Red Eléctrica (REData, sin token)."""

import calendar

from fuentes.descarga import pedir

URL = "https://apidatos.ree.es/es/datos/"
RUTAS = {"generacion": "generacion/estructura-generacion", "demanda": "demanda/evolucion"}


def peticion(dato, anio, mes):
    ultimo = calendar.monthrange(anio, mes)[1]
    return URL + RUTAS[dato], {
        "start_date": f"{anio}-{mes:02d}-01T00:00", "end_date": f"{anio}-{mes:02d}-{ultimo}T23:59",
        "time_trunc": "day", "geo_trunc": "electric_system", "geo_limit": "peninsular", "geo_ids": "8741",
    }


def descargar(dato, anio, mes):
    return pedir(*peticion(dato, anio, mes))
