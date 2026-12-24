"""Saca la hoja de índices del Excel de MIBGAS y la convierte al esquema común.

El Excel pesa 3,4 MB y cambia cada día, así que se guarda uno al mes. De cada cambio
se conserva una copia literal de la hoja que usamos, y de esa copia salen los datos.
"""

import csv
import hashlib
import io
from datetime import date, datetime, timedelta

from comun.esquema import ErrorDatos, Fila, sin_duplicados
from comun.horas import HORA_DIA_GAS, intervalo_dia

HOJA = "MIBGAS Indexes"
COLUMNA = "MIBGAS PVB Average Price Index Day-Ahead"


def hoja(excel):
    """La hoja de índices completa como CSV (bytes), sin cambiar ningún valor."""
    import openpyxl  # tarda en cargar y solo hace falta aquí
    try:
        filas = list(openpyxl.load_workbook(io.BytesIO(excel), read_only=True, data_only=True)[HOJA].iter_rows(values_only=True))
    except Exception as e:  # openpyxl lanza errores muy variados con un Excel roto
        raise ErrorDatos(f"Excel de MIBGAS no reconocido: {type(e).__name__}") from e
    salida = io.StringIO()
    csv.writer(salida, lineterminator="\n").writerows(
        [v.isoformat() if isinstance(v, datetime) else v for v in f] for f in filas if any(v is not None for v in f))
    return salida.getvalue().encode()


def leer(_nombre, contenido):
    huella, filas = hashlib.sha256(contenido).hexdigest(), []
    tabla = list(csv.reader(io.StringIO(contenido.decode())))
    cabecera = [c.split("\n")[0].strip() for c in tabla[0]] if tabla else []
    if COLUMNA not in cabecera or cabecera[0] != "Delivery day":
        raise ErrorDatos("hoja de MIBGAS con otras columnas")
    columna = cabecera.index(COLUMNA)
    for f in tabla[1:]:
        if not f[0] or not f[columna]:
            continue
        try:
            dia, valor = date.fromisoformat(f[0][:10]), float(f[columna])
        except ValueError as e:
            raise ErrorDatos(f"fila de MIBGAS no válida: {f[0]!r}, {f[columna]!r}") from e
        inicio, fin = intervalo_dia(dia, HORA_DIA_GAS)
        filas.append(Fila(inicio, fin, int((fin - inicio) / timedelta(minutes=1)), dia, 1, "gas diario", 0, dia, "ES",
                          "precio_medio", valor, "EUR/MWh", "MIBGAS", huella))
    if not filas:
        raise ErrorDatos("hoja de MIBGAS sin ningún precio")
    return sin_duplicados(filas)
