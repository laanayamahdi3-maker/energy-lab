"""Decide el estado de cada dato esperado a partir de la muestra descargada.

No descarga nada. Cada función recibe el contenido de un fichero y devuelve
Celda(estado, periodos encontrados, periodos esperados, nota).
"""

import csv
import io
import json
from collections import Counter
from datetime import date, datetime, timedelta
from typing import NamedTuple

from comun.esquema import ErrorDatos
from comun.horas import UTC, ZONA, duracion_min, intervalo_dia, periodos_del_dia
from normalizar import omie

ESTADOS = ("disponible", "incompleta", "vacía", "ausente", "duplicada",
           "formato desconocido", "no publicada", "error de descarga")


class Celda(NamedTuple):
    estado: str
    encontrados: int = 0
    esperados: int = 0
    nota: str = ""


def comparar(encontrados, esperados, repetidos=0):
    """Compara los periodos que hay con los que debería haber."""
    faltan, sobran = set(esperados) - set(encontrados), set(encontrados) - set(esperados)
    n, total = len(set(encontrados)), len(set(esperados))
    if sobran:
        return Celda("formato desconocido", n, total, f"{len(sobran)} periodos que no se esperaban")
    if repetidos:
        return Celda("duplicada", n, total, f"{repetidos} repetidos")
    if faltan:
        return Celda("incompleta", n, total, f"faltan {len(faltan)}")
    return Celda("disponible", n, total)


def sin_fichero(estado_descarga, detalle, dia, hoy):
    if estado_descarga == "error":
        return Celda("error de descarga", nota=detalle)
    # Los resultados de ayer pueden no haber salido aún; antes de eso, deberían estar
    return Celda("no publicada" if dia >= hoy else "ausente")


# --- OMIE -------------------------------------------------------------------

def _desde_hora(dia, hora, minutos):
    """Inicios UTC de los periodos del día a partir de una hora local."""
    inicio, fin = intervalo_dia(dia)
    todos = [inicio + timedelta(minutes=minutos * n) for n in range(periodos_del_dia(dia, minutos))]
    assert todos[-1] + timedelta(minutes=minutos) == fin
    return [t for t in todos if t.astimezone(ZONA).hour >= hora]


def esperados_intradiario(dia, sesion):
    """Inicios UTC que vende cada subasta. Las reglas cambiaron el 14 de junio de 2024."""
    minutos = duracion_min("intradiario", dia)
    if dia >= date(2024, 6, 14):
        return _desde_hora(dia, {1: 0, 2: 0, 3: 12}[sesion], minutos)
    esperados = _desde_hora(dia, {1: 0, 2: 0, 3: 0, 4: 4, 5: 7, 6: 12}[sesion], minutos)
    if sesion == 2:
        esperados += _desde_hora(dia - timedelta(days=1), 20, minutos)
    return esperados


def subasta(nombre, contenido, dia, sesion=0):
    """Mercado diario (sesión 0) o una subasta intradiaria."""
    esperados = (esperados_intradiario(dia, sesion) if sesion
                 else _desde_hora(dia, 0, duracion_min("diario", dia)))
    try:
        filas, repetidas = omie.leer(nombre, contenido)
    except omie.FicheroVacio:
        return Celda("vacía", 0, len(esperados), "fichero publicado sin precios")
    except ErrorDatos as e:
        return Celda("formato desconocido", 0, len(esperados), str(e))
    zonas = {z: {f.inicio_utc for f in filas if f.zona == z} for z in ("ES", "PT")}
    if zonas["ES"] != zonas["PT"]:
        return Celda("incompleta", len(zonas["ES"]), len(esperados), "España y Portugal no coinciden")
    return comparar(zonas["ES"], esperados, repetidas)


# Hasta el 22 de septiembre de 2026 había también columnas de Marruecos (MO)
COLUMNAS_CONTINUO = [[f"{que}{zona}" for que in ("Máximo", "Mínimo", "Medio") for zona in zonas]
                     for zonas in (("ES", "PT", "MO"), ("ES", "PT"))]


def continuo(contenido, dia):
    """Mercado continuo. Un 0 en precio máximo, mínimo y medio se cuenta como «sin negociación»."""
    esperados = range(1, periodos_del_dia(dia, duracion_min("intradiario", dia)) + 1)
    try:
        texto = contenido.decode("utf-8")
    except UnicodeDecodeError:
        texto = contenido.decode("latin-1")
    lineas = [l.split(";") for l in texto.splitlines()]
    cabecera = next((i for i, c in enumerate(lineas) if c[0] == "Año"), None)
    columnas = [x.strip() for x in lineas[cabecera][4:] if x.strip()] if cabecera is not None else []
    if columnas not in COLUMNAS_CONTINUO:
        return Celda("formato desconocido", 0, len(esperados), "cabecera distinta")
    periodos, sin_negocio = Counter(), 0
    for c in lineas[cabecera + 1:]:
        if not c[0].strip():
            continue
        try:
            fecha, periodo = date(*map(int, c[:3])), int(c[3])
            precios = dict(zip(columnas, (float(x.replace(",", ".")) for x in c[4:4 + len(columnas)]), strict=True))
        except ValueError:
            return Celda("formato desconocido", len(periodos), len(esperados), f"línea no válida: {c[:4]}")
        if fecha != dia:
            return Celda("formato desconocido", len(periodos), len(esperados), "contiene otro día")
        periodos[periodo] += 1
        sin_negocio += precios["MáximoES"] == precios["MínimoES"] == precios["MedioES"] == 0
    celda = comparar(periodos, esperados, sum(n - 1 for n in periodos.values()))
    nota = f"España sin negociación en {sin_negocio} periodos" if sin_negocio else ""
    return celda._replace(nota=celda.nota or nota)


# --- Datos diarios: Red Eléctrica y MIBGAS ----------------------------------

def por_dias(encontrados, dias, hoy, retraso=0):
    """{día: Celda} de una fuente con un valor por día.

    retraso: días que tarda la fuente en publicar; antes de eso no se considera ausente.
    """
    cuenta = Counter(encontrados)
    celdas = {}
    for dia in dias:
        if cuenta[dia] > 1:
            celdas[dia] = Celda("duplicada", 1, 1, f"{cuenta[dia] - 1} repetidos")
        elif cuenta[dia]:
            celdas[dia] = Celda("disponible", 1, 1)
        elif dia >= hoy - timedelta(days=retraso):
            celdas[dia] = Celda("no publicada", 0, 1)
        else:
            celdas[dia] = Celda("ausente", 0, 1)
    return celdas


def ree(contenido, serie):
    """Días locales con dato de una serie («Demanda», «Generación total», «Eólica»…)."""
    try:
        bloques = {b["type"]: b["attributes"]["values"] for b in json.loads(contenido)["included"]}
        return [datetime.fromisoformat(v["datetime"]).astimezone(ZONA).date()
                for v in bloques[serie] if v["value"] is not None]
    except (ValueError, KeyError, TypeError) as e:
        raise ErrorDatos(f"respuesta de REE no reconocida: {type(e).__name__}") from e


HOJA_GAS = "MIBGAS Indexes"
COLUMNA_GAS = "MIBGAS PVB Average Price Index Day-Ahead"


def gas(contenido):
    """Días de gas con precio medio del producto diario."""
    import openpyxl  # tarda en cargar y solo hace falta aquí
    try:
        libro = openpyxl.load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
        filas = libro[HOJA_GAS].iter_rows(values_only=True)
        cabecera = [str(c or "").split("\n")[0].strip() for c in next(filas)]
        columna = cabecera.index(COLUMNA_GAS)
        assert cabecera[0] == "Delivery day"
    except Exception as e:  # openpyxl lanza errores muy variados con un Excel roto
        raise ErrorDatos(f"Excel de MIBGAS no reconocido: {type(e).__name__}") from e
    return [f[0].date() for f in filas if isinstance(f[0], datetime) and isinstance(f[columna], (int, float))]


# --- Previsiones del tiempo -------------------------------------------------

def tiempo(contenido, puntos, variables, dias):
    """{(día UTC, variable): Celda}. Se esperan 24 horas en cada punto."""
    try:
        lugares = json.loads(contenido)
        assert len(lugares) == len(puntos)
        horas = {}
        for lugar in lugares:
            for variable in variables:
                for t, v in zip(lugar["hourly"]["time"], lugar["hourly"][variable], strict=True):
                    dia = datetime.fromisoformat(t).replace(tzinfo=UTC).date()
                    horas[dia, variable] = horas.get((dia, variable), 0) + (v is not None)
    except (ValueError, KeyError, TypeError, AssertionError) as e:
        raise ErrorDatos(f"respuesta de Open-Meteo no reconocida: {type(e).__name__}") from e
    total, celdas = 24 * len(puntos), {}
    for dia in dias:
        for variable in variables:
            n = horas.get((dia, variable), 0)
            estado = "disponible" if n == total else "incompleta" if n else "ausente"
            celdas[dia, variable] = Celda(estado, n, total, "" if n in (0, total) else f"faltan {total - n}")
    return celdas


# --- Resultado --------------------------------------------------------------

COLUMNAS = ("fuente", "serie", "dia", "estado", "encontrados", "esperados", "nota")


def a_csv(celdas):
    """celdas: {(fuente, serie, día): Celda}."""
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(COLUMNAS)
    escritor.writerows([*clave, *celda] for clave, celda in sorted(celdas.items()))
    return salida.getvalue()
