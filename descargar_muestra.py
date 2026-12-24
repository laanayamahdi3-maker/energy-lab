"""Descarga la muestra de cada fuente en privado/muestra (no se sube a GitHub).

Se puede repetir: lo que ya está descargado no se vuelve a pedir. Los errores no se
guardan, así que se reintentan en la siguiente ejecución.
    python descargar_muestra.py [omie] [ree] [gas] [tiempo]
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from comprobar.muestra import dias_omie, meses_ree, sesiones, tramos_tiempo, ANIOS_GAS
from fuentes import gas, omie, ree, tiempo

CARPETA = Path("privado") / "muestra"


def tareas(hoy):
    """(fuente, clave, función) de cada descarga. La función devuelve (nombre, Respuesta)."""
    for dia in dias_omie(hoy):
        for tipo in ("marginalpdbc", "precios_pibcic"):
            yield "omie", f"{tipo}_{dia:%Y%m%d}", lambda t=tipo, d=dia: omie.descargar(t, d)
        for s in sesiones(dia):
            yield "omie", f"marginalpibc_{dia:%Y%m%d}{s:02d}", lambda d=dia, s=s: omie.descargar("marginalpibc", d, s)
    for anio, mes in meses_ree(hoy):
        for dato in ree.RUTAS:
            n = f"{dato}_{anio}-{mes:02d}"
            yield "ree", n, lambda n=n, d=dato, a=anio, m=mes: (n + ".json", ree.descargar(d, a, m))
    for anio in ANIOS_GAS:
        yield "gas", str(anio), lambda a=anio: (f"{a}.xlsx", gas.descargar(a))
    for desde, hasta in tramos_tiempo():
        n = f"{desde}_{hasta}"
        yield "tiempo", n, lambda n=n, a=desde, b=hasta: (n + ".json", tiempo.descargar(a, b))


def main(elegidas):
    CARPETA.mkdir(parents=True, exist_ok=True)
    fecha = CARPETA / "fecha.txt"  # el día de la prueba, para que al repetirla dé lo mismo
    if not fecha.exists():
        fecha.write_text(date.today().isoformat())
    hoy = date.fromisoformat(fecha.read_text().strip())
    indice = CARPETA / "indice.json"
    hechas = json.loads(indice.read_text()) if indice.exists() else {}
    pendientes = [(f"{f}/{c}", f, fn) for f, c, fn in tareas(hoy)
                  if (not elegidas or f in elegidas) and hechas.get(f"{f}/{c}", {}).get("estado") in (None, "error")]

    def hacer(tarea):
        clave, fuente, funcion = tarea
        nombre, r = funcion()
        if r.estado == "ok":
            (CARPETA / fuente).mkdir(exist_ok=True)
            (CARPETA / fuente / nombre).write_bytes(r.contenido)
        return clave, {"fichero": f"{fuente}/{nombre}", "estado": r.estado, "detalle": r.detalle}

    with ThreadPoolExecutor(4) as grupo:  # pocas a la vez, para no molestar a las fuentes
        for clave, resultado in grupo.map(hacer, pendientes):
            hechas[clave] = resultado
    indice.write_text(json.dumps(dict(sorted(hechas.items())), indent=0, ensure_ascii=False))
    errores = [c for c, r in hechas.items() if r["estado"] == "error"]
    print(f"{len(pendientes)} descargas; {len(errores)} errores pendientes: {errores[:8]}")


if __name__ == "__main__":
    main(set(sys.argv[1:]))
