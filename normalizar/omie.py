"""Convierte los ficheros de precios de OMIE al esquema común. No descarga nada.

Formato original (mercado diario e intradiario de subastas):
    MARGINALPDBC;
    año;mes;día;periodo;precio Portugal;precio España;
    *
"""

import hashlib
import re
from datetime import date, timedelta

from comun.esquema import ErrorDatos, FicheroVacio, Fila, sin_duplicados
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


# Hasta el 22 de septiembre de 2026 había también columnas de Marruecos (MO), siempre a cero
COLUMNAS_CONTINUO = [[f"{que}{zona}" for que in ("Máximo", "Mínimo", "Medio") for zona in zonas]
                     for zonas in (("ES", "PT", "MO"), ("ES", "PT"))]


NUMERO = re.compile(r"-?(\d+|\d{1,3}(\.\d{3})+(?=,))(,\d+)?")


def _numero(texto):
    """«4.841,69» → 4841.69. El continuo usa coma decimal y punto de miles."""
    if not NUMERO.fullmatch(texto):
        raise ValueError(f"número no reconocido: {texto!r}")
    return float(texto.replace(".", "").replace(",", "."))


def lineas_continuo(contenido, dia):
    """[(periodo, {columna: precio})] de un fichero del mercado continuo."""
    try:
        texto = contenido.decode("utf-8")
    except UnicodeDecodeError:
        texto = contenido.decode("latin-1")
    lineas = [l.split(";") for l in texto.splitlines()]
    cabecera = next((i for i, c in enumerate(lineas) if c[0] == "Año"), None)
    columnas = [x.strip() for x in lineas[cabecera][4:] if x.strip()] if cabecera is not None else []
    if columnas not in COLUMNAS_CONTINUO:
        raise ErrorDatos("cabecera distinta")
    if set("".join(lineas[-1])) or len(lineas[-1]) < 2:
        raise ErrorDatos("falta la línea final; puede estar cortado")
    salida = []
    for c in lineas[cabecera + 1:-1]:
        try:
            fecha, periodo = date(*map(int, c[:3])), int(c[3])
            precios = dict(zip(columnas, map(_numero, c[4:4 + len(columnas)]), strict=True))
        except (ValueError, IndexError) as e:
            raise ErrorDatos(f"línea no válida: {c[:4]}") from e
        if fecha != dia:
            raise ErrorDatos("contiene otro día")
        salida.append((periodo, precios))
    if not salida:
        raise FicheroVacio("fichero sin ningún periodo")
    return salida


def leer_continuo(nombre, contenido):
    """(filas, repetidas descartadas) del mercado continuo.

    Si máximo, mínimo y medio son 0 a la vez, no hubo negociación: no se crea ninguna
    fila, porque guardar un 0 sería inventar un precio.
    """
    m = re.fullmatch(r"precios_pibcic_(\d{4})(\d{2})(\d{2})\.\d+", nombre)
    if not m:
        raise ErrorDatos(f"nombre de fichero desconocido: {nombre!r}")
    dia = date(int(m[1]), int(m[2]), int(m[3]))
    huella, minutos, filas = hashlib.sha256(contenido).hexdigest(), duracion_min("intradiario", dia), []
    for periodo, p in lineas_continuo(contenido, dia):
        try:
            inicio, fin = intervalo_periodo(dia, periodo, minutos)
        except ValueError as e:
            raise ErrorDatos(f"{nombre}: {e}") from e
        for zona in ("ES", "PT"):
            valores = {"precio_max": p[f"Máximo{zona}"], "precio_min": p[f"Mínimo{zona}"], "precio_medio": p[f"Medio{zona}"]}
            if any(valores.values()):
                filas += [Fila(inicio, fin, minutos, dia, periodo, "continuo", 0, dia, zona, variable, valor,
                               "EUR/MWh", "OMIE", huella) for variable, valor in valores.items()]
    return sin_duplicados(filas)
