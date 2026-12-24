"""Qué fuentes hay, cómo se lee cada una y dónde se guarda."""

import json
from pathlib import Path

from comun.almacen import Almacen, Fuente, version_omie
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
}
# Red Eléctrica: privada hasta que aclaren si se puede publicar una copia
RAICES = {"omie": PUBLICO, "ree": PRIVADO, "gas": PUBLICO, "tiempo": PUBLICO}


def almacen(nombre, raices=RAICES):
    return Almacen(raices[nombre], FUENTES[nombre])
