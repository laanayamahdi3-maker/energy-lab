"""Pasa la muestra de privado/muestra al almacén y crea los datos normalizados. No usa internet.

    python procesar_muestra.py

Se puede repetir: si no hay nada nuevo, no cambia ningún fichero.
"""

import json
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import requests

from catalogo import FUENTES, almacen
from fuentes import gas as f_gas
from fuentes import omie as f_omie
from fuentes import ree as f_ree
from fuentes import tiempo as f_tiempo
from normalizar import gas as n_gas

MUESTRA = Path("privado") / "muestra"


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
    url = direccion(f_gas.peticion(clave))
    resultado = a.guardar(clave, f"indices_{clave}.csv", n_gas.hoja(contenido), momento, url)
    a.archivar(f"excel/{clave}", f"excel/MIBGAS_Data_{clave}_{momento[:7]}.xlsx", contenido, momento, url)  # uno al mes
    return resultado


def procesar(fuente):
    a, indice, cuenta = almacen(fuente), json.loads((MUESTRA / "indice.json").read_text()), Counter()
    for clave, d in indice.items():
        if clave.startswith(fuente + "/") and d["estado"] == "ok":
            ruta = MUESTRA / d["fichero"]
            momento = datetime.fromtimestamp(ruta.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            cuenta[guardar_original(a, fuente, clave.split("/")[1], ruta.name, ruta.read_bytes(), momento)] += 1
    a.cerrar()
    escritos, cambios = a.normalizar()
    return f"{fuente}: originales {dict(cuenta)}; {escritos} ficheros normalizados escritos; {cambios} valores corregidos"


if __name__ == "__main__":
    with ProcessPoolExecutor() as grupo:
        for linea in grupo.map(procesar, sys.argv[1:] or FUENTES):
            print(linea)
