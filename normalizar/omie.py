"""Convierte los ficheros de precios de OMIE al esquema común. No descarga nada.

Formato original (mercado diario e intradiario de subastas):
    MARGINALPDBC;
    año;mes;día;periodo;precio Portugal;precio España;
    *
"""

import hashlib
import re
from datetime import date, timedelta

from comun.esquema import ErrorDatos, Fila, sin_duplicados
from comun.horas import duracion_min, intervalo_periodo

NOMBRE = re.compile(r"(marginalpdbc|marginalpibc)_(\d{4})(\d{2})(\d{2})(\d{2})?\.(\d+)")
MERCADOS = {"marginalpdbc": "diario", "marginalpibc": "intradiario"}


class FicheroVacio(ErrorDatos):
    """El fichero está completo pero no trae precios. OMIE lo publica así algunos días."""


def leer(nombre, contenido):
    """(filas, repetidas descartadas) a partir del nombre y los bytes del fichero original."""
    m = NOMBRE.fullmatch(nombre)
    if not m or (m[1] == "marginalpibc") != bool(m[5]):
        raise ErrorDatos(f"nombre de fichero desconocido: {nombre!r}")
    mercado, sesion = MERCADOS[m[1]], int(m[5] or 0)
    dia = date(int(m[2]), int(m[3]), int(m[4]))
    # Hasta junio de 2024, la 2.ª subasta también vendía las últimas horas del día anterior
    dias = {dia, dia - timedelta(days=1)} if mercado == "intradiario" and sesion == 2 else {dia}
    lineas = [l.strip() for l in contenido.decode("latin-1").splitlines() if l.strip()]
    if not lineas or lineas[0].rstrip(";").upper() != m[1].upper():
        raise ErrorDatos(f"{nombre}: no empieza por {m[1].upper()}; puede ser una página de error")
    if lineas[-1] != "*":
        raise ErrorDatos(f"{nombre}: falta el final (*); puede estar cortado")

    huella = hashlib.sha256(contenido).hexdigest()
    filas = []
    for linea in lineas[1:-1]:
        campos = linea.rstrip(";").split(";")
        if len(campos) != 6:
            raise ErrorDatos(f"{nombre}: se esperaban 6 columnas en {linea!r}")
        try:
            fecha, periodo = date(*map(int, campos[:3])), int(campos[3])
            precios = {"PT": float(campos[4]), "ES": float(campos[5])}
            minutos = duracion_min(mercado, fecha)
            inicio, fin = intervalo_periodo(fecha, periodo, minutos)
        except ValueError as e:
            raise ErrorDatos(f"{nombre}: línea no válida {linea!r}: {e}") from e
        if fecha not in dias:
            raise ErrorDatos(f"{nombre}: contiene datos de otro día: {linea!r}")
        filas += [Fila(inicio, fin, minutos, fecha, periodo, mercado, sesion, dia, zona,
                       "precio", valor, "EUR/MWh", "OMIE", huella)
                  for zona, valor in precios.items()]
    if not filas:
        raise FicheroVacio(f"{nombre}: OMIE lo publicó sin ningún periodo")
    return sin_duplicados(filas)
