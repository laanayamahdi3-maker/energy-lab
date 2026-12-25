"""Descarga con reintentos. Distingue «no existe» de «no se pudo preguntar»."""

import time
from dataclasses import dataclass

import requests

LIMITE = "HTTP 429"
LIMITE_DIARIO = f"{LIMITE}: límite diario agotado"

AGENTE = "energy-lab (uso educativo)"


@dataclass(frozen=True)
class Respuesta:
    estado: str  # "ok", "no_existe" o "error"
    contenido: bytes = b""
    detalle: str = ""


def pedir(url, params=None, intentos=4, espera=3, sesion=requests):
    """Solo un 404 significa que el dato no existe. Todo lo demás es un error de descarga."""
    detalle = ""
    for n in range(intentos):
        if n:
            time.sleep(espera * 2 ** (n - 1))
        try:
            r = sesion.get(url, params=params, timeout=60, headers={"User-Agent": AGENTE})
        except requests.RequestException as e:
            detalle = type(e).__name__
            continue
        if r.status_code == 200:
            return Respuesta("ok", r.content)
        if r.status_code == 404:
            return Respuesta("no_existe")
        detalle = f"HTTP {r.status_code}"
        if r.status_code == 429:  # límite de uso: insistir enseguida no sirve
            if "daily" in r.text.lower():
                detalle = LIMITE_DIARIO
            break
    return Respuesta("error", detalle=detalle)
