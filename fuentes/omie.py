"""Descarga ficheros de precios de OMIE. No los interpreta."""

from fuentes.descarga import Respuesta, pedir

URL = "https://www.omie.es/es/file-download"
VERSIONES = (1, 2, 3, 4)  # cuando OMIE corrige un día, la versión anterior deja de estar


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
