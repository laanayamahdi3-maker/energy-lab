"""Descarga ficheros de precios de OMIE. No los interpreta."""

from datetime import date

from fuentes.descarga import Respuesta, pedir

URL = "https://www.omie.es/es/file-download"
VERSIONES = (1, 2, 3, 4)  # cuando OMIE corrige un día, la versión anterior deja de estar

PRIMER_DIA_3_SUBASTAS = date(2024, 6, 14)


def sesiones(dia):
    """Subastas intradiarias de ese día: 6 hasta el 13 de junio de 2024 y 3 después."""
    return range(1, 7) if dia < PRIMER_DIA_3_SUBASTAS else range(1, 4)


def nombre(tipo, dia, sesion=None, version=1):
    return f"{tipo}_{dia:%Y%m%d}{'' if sesion is None else f'{sesion:02d}'}.{version}"


def peticion(fichero):
    return URL, {"parents": fichero.split("_2")[0], "filename": fichero}


def descargar(tipo, dia, sesion=None, pedir=pedir):
    """(nombre del fichero, Respuesta) de la primera versión que exista."""
    for version in VERSIONES:
        fichero = nombre(tipo, dia, sesion, version)
        r = pedir(*peticion(fichero))
        if r.estado != "no_existe":
            return fichero, r
    return nombre(tipo, dia, sesion), Respuesta("no_existe")
