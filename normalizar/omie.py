"""Convierte los ficheros de precios de OMIE al esquema común. No descarga nada.

Formato original (mercado diario e intradiario de subastas):
    MARGINALPDBC;
    año;mes;día;periodo;precio Portugal;precio España;
    *
"""

import hashlib
import re
from datetime import date

from comun.esquema import ErrorDatos, Fila, sin_duplicados
from comun.horas import duracion_min, intervalo_periodo

NOMBRE = re.compile(r"(marginalpdbc|marginalpibc)_(\d{4})(\d{2})(\d{2})(\d{2})?\.(\d+)")
MERCADOS = {"marginalpdbc": "diario", "marginalpibc": "intradiario"}


def leer(nombre, contenido):
    """(filas, repetidas descartadas) a partir del nombre y los bytes del fichero original."""
    m = NOMBRE.fullmatch(nombre)
    if not m or (m[1] == "marginalpibc") != bool(m[5]):
        raise ErrorDatos(f"nombre de fichero desconocido: {nombre!r}")
    mercado, sesion = MERCADOS[m[1]], int(m[5] or 0)
    dia = date(int(m[2]), int(m[3]), int(m[4]))
    lineas = [l.strip() for l in contenido.decode("latin-1").splitlines() if l.strip()]
    if not lineas or lineas[0].rstrip(";").upper() != m[1].upper():
        raise ErrorDatos(f"{nombre}: no empieza por {m[1].upper()}; puede ser una página de error")
    if lineas[-1] != "*":
        raise ErrorDatos(f"{nombre}: falta el final (*); puede estar cortado")

    huella = hashlib.sha256(contenido).hexdigest()
    minutos = duracion_min(mercado, dia)
    filas = []
    for linea in lineas[1:-1]:
        campos = linea.rstrip(";").split(";")
        if len(campos) != 6:
            raise ErrorDatos(f"{nombre}: se esperaban 6 columnas en {linea!r}")
        try:
            fecha, periodo = date(*map(int, campos[:3])), int(campos[3])
            precios = {"PT": float(campos[4]), "ES": float(campos[5])}
            inicio, fin = intervalo_periodo(dia, periodo, minutos)
        except ValueError as e:
            raise ErrorDatos(f"{nombre}: línea no válida {linea!r}: {e}") from e
        if fecha != dia:
            raise ErrorDatos(f"{nombre}: contiene datos de otro día: {linea!r}")
        filas += [Fila(inicio, fin, minutos, dia, periodo, mercado, sesion, zona,
                       "precio", valor, "EUR/MWh", "OMIE", huella)
                  for zona, valor in precios.items()]
    if not filas:
        raise ErrorDatos(f"{nombre}: no tiene ningún periodo")
    return sin_duplicados(filas)
