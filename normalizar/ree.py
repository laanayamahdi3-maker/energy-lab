"""Convierte las respuestas de Red Eléctrica (un valor por día) al esquema común."""

import hashlib
import json
import re
import unicodedata
from datetime import datetime, timedelta

from comun.esquema import ErrorDatos, Fila, sin_duplicados
from comun.horas import ZONA, intervalo_dia


def variable(nombre):
    """«Turbina de vapor» → «generacion_turbina_de_vapor»."""
    if nombre == "Demanda":
        return "demanda"
    limpio = unicodedata.normalize("NFKD", nombre.removeprefix("Generación ")).encode("ascii", "ignore").decode()
    return "generacion_" + re.sub(r"[^a-z0-9]+", "_", limpio.lower()).strip("_")


def leer(_nombre, contenido):
    huella, filas = hashlib.sha256(contenido).hexdigest(), []
    try:
        for bloque in json.loads(contenido)["included"]:
            for v in bloque["attributes"]["values"]:
                if v["value"] is None:
                    continue
                dia = datetime.fromisoformat(v["datetime"]).astimezone(ZONA).date()
                inicio, fin = intervalo_dia(dia)
                filas.append(Fila(inicio, fin, int((fin - inicio) / timedelta(minutes=1)), dia, 1, "sistema", 0, dia,
                                  "ES-peninsula", variable(bloque["type"]), float(v["value"]), "MWh", "REE", huella))
    except ErrorDatos:
        raise
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise ErrorDatos(f"respuesta de REE no reconocida: {type(e).__name__}") from e
    if not filas:
        raise ErrorDatos("respuesta de REE sin ningún valor")
    return sin_duplicados(filas)
