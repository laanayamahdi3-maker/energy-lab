"""Qué fuentes hay, cómo se lee cada una y dónde se guarda."""

import json
import re
from datetime import datetime
from pathlib import Path

import requests

from comun.almacen import Almacen, Fuente, version_omie
from fuentes import gas as f_gas
from fuentes import omie as f_omie
from fuentes import ree as f_ree
from fuentes import tiempo as f_tiempo
from normalizar import gas, omie, ree, tiempo

PUBLICO = Path("datos")
PRIVADO = Path("privado") / "datos"  # no se sube a GitHub


def _leer_omie(nombre, contenido):
    return (omie.leer_continuo if nombre.startswith("precios_pibcic") else omie.leer)(nombre, contenido)


def _esencia_ree(contenido):
    """Sin la información de caché, que cambia en cada descarga."""
    datos = json.loads(contenido)
    datos["data"].pop("meta", None)
    return datos


def _esencia_tiempo(contenido):
    """Sin lo que tardó el servidor en responder."""
    return [{k: v for k, v in lugar.items() if k != "generationtime_ms"} for lugar in json.loads(contenido)]


FUENTES = {
    # En REE se cuentan días: una tecnología puede desaparecer de un día al revisarse
    # Las subastas se agrupan por fecha_sesion, para que cada original vaya a un solo fichero
    "omie": Fuente("omie", _leer_omie, lambda f: f"{f.mercado}/{f.fecha_sesion:%Y-%m}", version=version_omie),
    "ree": Fuente("ree", ree.leer, lambda f: f"{f.variable.split('_')[0]}/{f.fecha_mercado:%Y-%m}", _esencia_ree,
                  contar=lambda filas: len({f.fecha_mercado for f in filas})),
    "gas": Fuente("gas", gas.leer, lambda f: f"diario/{f.fecha_mercado:%Y}"),
    "tiempo": Fuente("tiempo", tiempo.leer, lambda f: f"prevision/{f.valido_utc:%Y-%m}", _esencia_tiempo),
    "pronostico": Fuente("pronostico", tiempo.leer_ahora, lambda f: f"captura/{f.disponible_utc:%Y-%m}", _esencia_tiempo),
}
# Red Eléctrica: privada hasta que aclaren si se puede publicar una copia
RAICES = {"omie": PUBLICO, "ree": PRIVADO, "gas": PUBLICO, "tiempo": PUBLICO, "pronostico": PUBLICO}


def almacen(nombre, raices=RAICES):
    return Almacen(raices[nombre], FUENTES[nombre])


def direccion(peticion):
    url, params = peticion
    return requests.Request("GET", url, params=params).prepare().url


def guardar_original(a, fuente, clave, nombre, contenido, momento):
    """Cada fuente tiene su forma de nombrar y agrupar los ficheros."""
    if fuente == "omie":
        anio = re.search(r"_(\d{4})", nombre)[1]
        return a.guardar(clave, nombre, contenido, momento, direccion(f_omie.peticion(nombre)), f"{nombre.split('_2')[0]}/{anio}")
    if fuente == "ree":
        dato, anio, mes = re.fullmatch(r"(\w+)_(\d{4})-(\d{2})\.json", nombre).groups()
        return a.guardar(clave, nombre, contenido, momento, direccion(f_ree.peticion(dato, int(anio), int(mes))))
    if fuente == "tiempo":
        desde, hasta = (datetime.fromisoformat(x) for x in Path(nombre).stem.split("_"))
        return a.guardar(clave, nombre, contenido, momento, direccion(f_tiempo.peticion(desde.date(), hasta.date())))
    if fuente == "pronostico":
        return a.guardar(clave, nombre, contenido, momento, direccion(f_tiempo.peticion_ahora()))
    url = direccion(f_gas.peticion(clave))
    resultado = a.guardar(clave, f"indices_{clave}.csv", gas.hoja(contenido), momento, url)
    a.archivar(f"excel/{clave}", f"excel/MIBGAS_Data_{clave}_{momento[:7]}.xlsx", contenido, momento, url)  # uno al mes
    return resultado
