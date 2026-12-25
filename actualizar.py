"""Pone al día los datos: pide lo que falta y vuelve a mirar lo reciente, por si algo cambió.

    python actualizar.py             cada día
    python actualizar.py --completa  cada mes: vuelve a consultar todo el historial de OMIE y MIBGAS

Una corrección no borra nada: el fichero nuevo se guarda junto al anterior y cada valor
que cambia se anota en datos/cambios/. Termina con error si algo no se pudo descargar o
si llegó un fichero que no se entiende, pero lo demás queda guardado.
"""

import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone

import cobertura
import historial
from catalogo import almacen, guardar_original
from fuentes import tiempo
from fuentes.descarga import LIMITE_DIARIO

DIAS_OMIE = 10
DIAS_TIEMPO = 4  # un tramo recién terminado se mira unos días más, por si le faltaban horas
INTENTOS = 3
ESPERA = 70  # segundos: el límite de uso de Open-Meteo se cuenta por minutos
FUENTES = ("omie", "gas", "tiempo", "pronostico")


def reciente(fuente, hoy, completa=False):
    """Función que dice si hay que volver a consultar una clave que ya está guardada."""
    if fuente == "omie":
        desde = f"{hoy - timedelta(days=DIAS_OMIE):%Y%m%d}"
        return lambda clave: completa or re.search(r"_(\d{8})", clave)[1] >= desde
    if fuente == "gas":  # en enero, también el año anterior
        return lambda clave: completa or int(clave) >= (hoy - timedelta(days=31)).year
    # Una previsión ya emitida no se reescribe: solo se completan los últimos tramos
    return lambda clave: clave.split("_")[1] >= str(hoy - timedelta(days=DIAS_TIEMPO))


def capturar_pronostico(hoy, descargar=tiempo.descargar_ahora):
    """Guarda la previsión del momento. Devuelve lo que falló, como historial.descargar."""
    a = almacen("pronostico")
    momento = lambda: datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    clave, nombre, r, meta = descargar(a.vigentes())
    if r.estado == "ok":
        resultado = guardar_original(a, "pronostico", clave, nombre, r.contenido, momento())
        a.archivar(f"emision/{clave}", f"emision/{nombre}", meta, momento(), tiempo.URL_EMISION)
        a.sin_fichero.pop(str(hoy), None)
    else:
        resultado = r.estado
        if r.estado == "error":
            a.sin_fichero[str(hoy)] = {"clave": str(hoy), "estado": "error", "detalle": r.detalle, "consultado_utc": momento()}
    a.cerrar()
    print(f"pronostico: {clave} {resultado} {r.detalle}", flush=True)
    return {str(hoy): r.detalle} if r.estado == "error" else {}


def descargar(fuente, hoy, completa):
    """Descarga con reintentos: el segundo y el tercero piden solo lo que falló."""
    repetir = reciente(fuente, hoy, completa)
    for intento in range(INTENTOS):
        if intento:
            time.sleep(ESPERA)
        fallidas = capturar_pronostico(hoy) if fuente == "pronostico" else historial.descargar(fuente, hoy, repetir)
        if not fallidas or LIMITE_DIARIO in fallidas.values():  # hasta mañana no sirve de nada insistir
            break
        repetir = fallidas.__contains__
    return fallidas


def rechazados(a):
    return {(e["clave"], e["sha256"]): e for e in a.manifiesto if e["estado"] == "rechazado"}


def actualizar(hoy, completa=False):
    """[(fuente, ficheros nuevos, valores corregidos, problemas)]."""
    informe = []
    for fuente in FUENTES:
        antes = almacen(fuente)
        fallidas = descargar(fuente, hoy, completa)
        a = almacen(fuente)
        _, cambios = a.normalizar()
        problemas = [f"no se pudo descargar {c} ({motivo})" for c, motivo in fallidas.items()]
        # Un fichero ya rechazado otro día no se vuelve a avisar
        problemas += [f"rechazado {e['nombre']}: {e['motivo']}" for clave, e in rechazados(a).items() if clave not in rechazados(antes)]
        nuevos = len({e["fichero"] for e in a.manifiesto} - {e["fichero"] for e in antes.manifiesto} - {""})
        informe.append((fuente, nuevos, cambios, problemas))
    cobertura.crear()
    return informe


def en_texto(informe, hoy):
    lineas = [f"## Datos del {hoy}", "", "| Fuente | Ficheros nuevos | Valores corregidos | Problemas |", "|---|---|---|---|"]
    lineas += [f"| {f} | {nuevos} | {cambios} | {len(problemas) or '–'} |" for f, nuevos, cambios, problemas in informe]
    return "\n".join(lineas + [""] + [f"- {f}: {p}" for f, _, _, problemas in informe for p in problemas]) + "\n"


def main(argumentos):
    hoy = datetime.now(timezone.utc).date()
    informe = actualizar(hoy, "--completa" in argumentos)
    texto = en_texto(informe, hoy)
    print(texto)
    if "GITHUB_STEP_SUMMARY" in os.environ:  # el resumen que se ve en la pestaña Actions
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(texto)
    return 1 if any(problemas for *_, problemas in informe) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
