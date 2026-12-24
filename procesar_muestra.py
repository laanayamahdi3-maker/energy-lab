"""Pasa la muestra de privado/muestra al almacén y crea los datos normalizados. No usa internet.

    python procesar_muestra.py

Se puede repetir: si no hay nada nuevo, no cambia ningún fichero.
"""

import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from catalogo import FUENTES, almacen, guardar_original

MUESTRA = Path("privado") / "muestra"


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
