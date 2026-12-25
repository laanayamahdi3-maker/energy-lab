"""Descarga el historial completo y lo guarda en el almacén.

    python historial.py [omie] [gas] [tiempo]

Se puede cortar y repetir: solo pide lo que falta. Red Eléctrica no está incluida:
antes tiene que aclarar si se puede publicar una copia de sus datos.
"""

import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from catalogo import almacen, guardar_original
from comun.esquema import ErrorDatos
from fuentes import gas, omie, tiempo
from fuentes.descarga import LIMITE, Respuesta

INICIO = date(2024, 1, 1)
INICIO_TIEMPO = date(2024, 3, 1)  # antes no hay previsiones con 2 días de antelación
LOTE = 200


def dias(desde, hasta):
    return [desde + timedelta(days=n) for n in range((hasta - desde).days + 1)]


def tramos_tiempo(hoy):
    """[(clave, desde, hasta)]: del 1 al 14, del 15 al 28 y el resto de cada mes, hasta ayer.

    La clave es la del tramo entero, aunque el último todavía no haya terminado.
    """
    salida, ayer = [], hoy - timedelta(days=1)
    mes = INICIO_TIEMPO
    while mes <= ayer:
        siguiente = (mes + timedelta(days=32)).replace(day=1)
        for primero in (1, 15, 29):
            if primero > (siguiente - timedelta(days=1)).day or mes.replace(day=primero) > ayer:
                continue
            desde = mes.replace(day=primero)
            hasta = min(desde + timedelta(days=13), siguiente - timedelta(days=1))
            salida.append((f"{desde}_{hasta}", desde, min(hasta, ayer)))
        mes = siguiente
    return salida


def tareas_omie(hoy):
    for dia in dias(INICIO, hoy):
        for tipo in ("marginalpdbc", "precios_pibcic"):
            yield f"{tipo}_{dia:%Y%m%d}", lambda t=tipo, d=dia: omie.descargar(t, d)
        for s in omie.sesiones(dia):
            yield f"marginalpibc_{dia:%Y%m%d}{s:02d}", lambda d=dia, s=s: omie.descargar("marginalpibc", d, s)


def tareas_gas(hoy):
    for anio in range(INICIO.year, hoy.year + 1):
        yield str(anio), lambda a=anio: (f"{a}.xlsx", gas.descargar(a))


def tareas_tiempo(hoy):
    for clave, desde, hasta in tramos_tiempo(hoy):
        yield clave, lambda a=desde, b=hasta: (f"{a}_{b}.json", tiempo.descargar(a, b))


TAREAS = {"omie": tareas_omie, "gas": tareas_gas, "tiempo": tareas_tiempo}
A_LA_VEZ = {"omie": 5, "gas": 1, "tiempo": 1}
MAX_LIMITE = 5  # tras tantos rechazos seguidos por límite de uso, deja de pedir
PAUSA = {"omie": 0, "gas": 0, "tiempo": 4}  # segundos entre peticiones


def descargar(fuente, hoy, repetir=lambda clave: False):
    """Pide lo que falta y, además, lo ya guardado que diga «repetir». Devuelve {clave: motivo} de lo que falló."""
    a, cuenta = almacen(fuente), Counter()
    hechas = a.vigentes()
    pendientes = [t for t in TAREAS[fuente](hoy) if t[0] not in hechas or repetir(t[0])]
    print(f"{fuente}: {len(pendientes)} por consultar", flush=True)

    seguidos, fallidas = 0, {}

    def hacer(tarea):
        nonlocal seguidos
        if seguidos >= MAX_LIMITE:
            nombre, r = "", Respuesta("error", detalle="sin pedir: límite de uso agotado")
        else:
            nombre, r = tarea[1]()
            seguidos = seguidos + 1 if r.detalle.startswith(LIMITE) else 0
            time.sleep(PAUSA[fuente])
        return tarea[0], nombre, r, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with ThreadPoolExecutor(A_LA_VEZ[fuente]) as grupo:
        for i in range(0, len(pendientes), LOTE):
            for clave, nombre, r, momento in grupo.map(hacer, pendientes[i:i + LOTE]):
                if r.estado == "ok":
                    try:
                        cuenta[guardar_original(a, fuente, clave, nombre, r.contenido, momento)] += 1
                        a.sin_fichero.pop(clave, None)
                        continue
                    except ErrorDatos as e:  # ni siquiera es un fichero de esa fuente
                        r = Respuesta("error", detalle=str(e))
                cuenta[r.estado] += 1
                if r.estado == "error":
                    fallidas[clave] = r.detalle
                if clave not in hechas:  # si ya hay uno bueno, sigue valiendo
                    a.sin_fichero[clave] = {"clave": clave, "estado": r.estado, "detalle": r.detalle, "consultado_utc": momento}
            a.cerrar()  # cada lote queda guardado
            print(f"{fuente}: {i + len(pendientes[i:i + LOTE])}/{len(pendientes)} {dict(cuenta)}", flush=True)
    return fallidas


if __name__ == "__main__":
    errores = sum(len(descargar(f, date.today())) for f in sys.argv[1:] or TAREAS)
    print(f"errores: {errores}")
    sys.exit(1 if errores else 0)
