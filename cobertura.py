"""Crea la matriz de cobertura a partir de la muestra de privado/muestra. No usa internet.

    python cobertura.py

Escribe datos/cobertura/muestra.csv (un estado por fuente, serie y día) y
docs/cobertura.md (el resumen). No contienen ningún valor de las fuentes, solo recuentos.
"""

import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

from comprobar import cobertura as c
from comprobar.muestra import (ANIOS_GAS, dias_del_mes, dias_omie, meses_ree, sesiones,
                               tramos_tiempo)
from comun.esquema import ErrorDatos
from fuentes.tiempo import PUNTOS, VARIABLES

MUESTRA = Path("privado") / "muestra"
SERIES_REE = {"demanda": ["Demanda"], "generacion": ["Generación total", "Eólica", "Solar fotovoltaica"]}
NOMBRES_TIEMPO = {"wind_speed_100m_previous_day2": "Viento, 2 días antes",
                  "shortwave_radiation_previous_day2": "Radiación solar, 2 días antes"}
RETRASO_REE = 1  # hoy se publica como pronto lo de ayer


def matriz(indice, leer, hoy):
    """{(fuente, serie, día): Celda}. leer(fichero) devuelve sus bytes."""
    celdas = {}

    def abrir(clave):
        d = indice.get(clave, {"estado": "error", "detalle": "sin descargar", "fichero": ""})
        return d, leer(d["fichero"]) if d["estado"] == "ok" else None

    for dia in dias_omie(hoy):
        previstas = [("Mercado diario", f"marginalpdbc_{dia:%Y%m%d}", 0),
                     ("Mercado continuo", f"precios_pibcic_{dia:%Y%m%d}", None)]
        previstas += [(f"Subasta intradiaria {s}", f"marginalpibc_{dia:%Y%m%d}{s:02d}", s) for s in sesiones(dia)]
        for serie, clave, sesion in previstas:
            d, contenido = abrir(f"omie/{clave}")
            if contenido is None:
                celda = c.sin_fichero(d["estado"], d["detalle"], dia, hoy)
            elif sesion is None:
                celda = c.continuo(contenido, dia)
            else:
                celda = c.subasta(d["fichero"].split("/")[1], contenido, dia, sesion)
            version = d["fichero"].rsplit(".", 1)[-1]
            if contenido is not None and version != "1":
                celda = celda._replace(nota=f"{celda.nota} versión {version}: OMIE lo corrigió".strip())
            celdas["OMIE", serie, dia] = celda

    def diaria(fuente, serie, clave, dias, extraer, retraso):
        d, contenido = abrir(clave)
        try:
            if contenido is None:
                nuevas = {dia: c.sin_fichero(d["estado"], d["detalle"], dia, hoy) for dia in dias}
            else:
                nuevas = c.por_dias(extraer(contenido), dias, hoy, retraso)
        except ErrorDatos as e:
            nuevas = {dia: c.Celda("formato desconocido", nota=str(e)) for dia in dias}
        celdas.update({(fuente, serie, dia): celda for dia, celda in nuevas.items()})

    for anio, mes in meses_ree(hoy):
        for dato, series in SERIES_REE.items():
            for serie in series:
                diaria("Red Eléctrica", serie, f"ree/{dato}_{anio}-{mes:02d}", list(dias_del_mes(anio, mes)),
                       lambda x, s=serie: c.ree(x, s), RETRASO_REE)
    for anio in ANIOS_GAS:
        dias = [date(anio, 1, 1) + timedelta(days=n) for n in range(366)]
        diaria("MIBGAS", "Gas, precio medio diario", f"gas/{anio}", [d for d in dias if d.year == anio], c.gas, 0)

    for desde, hasta in tramos_tiempo():
        dias = [desde + timedelta(days=n) for n in range((hasta - desde).days + 1)]
        d, contenido = abrir(f"tiempo/{desde}_{hasta}")
        if contenido is None:
            nuevas = {(dia, v): c.Celda("error de descarga", nota=d["detalle"]) for dia in dias for v in VARIABLES}
        else:
            nuevas = c.tiempo(contenido, PUNTOS, VARIABLES, dias)
        for (dia, v), celda in nuevas.items():
            celdas["Open-Meteo", NOMBRES_TIEMPO[v], dia] = celda
    return celdas


def tramos(dias):
    """«2024-01-01 a 2024-01-03, 2024-01-07» a partir de una lista de días."""
    grupos = []
    for dia in sorted(dias):
        if grupos and dia - grupos[-1][1] == timedelta(days=1):
            grupos[-1][1] = dia
        else:
            grupos.append([dia, dia])
    return ", ".join(f"{a}" if a == b else f"{a} a {b}" for a, b in grupos)


def resumen(celdas, hoy):
    por_serie, incidencias = defaultdict(Counter), defaultdict(list)
    for (fuente, serie, dia), celda in celdas.items():
        por_serie[fuente, serie][celda.estado] += 1
        if celda.estado != "disponible":
            incidencias[fuente, serie, celda.estado, celda.nota].append(dia)
        elif "OMIE lo corrigió" in celda.nota:
            incidencias[fuente, serie, "disponible, corregido", celda.nota].append(dia)
    usados = [e for e in c.ESTADOS if any(n[e] for n in por_serie.values())]
    lineas = [
        "# Matriz de cobertura de la muestra", "",
        f"Prueba hecha el {hoy}. Los números son días. El detalle de cada día está en "
        "[muestra.csv](../datos/cobertura/muestra.csv).", "",
        "Este fichero lo crea `cobertura.py`; no lo edites a mano.", "",
        "| Fuente | Serie | Probados | " + " | ".join(e.capitalize() for e in usados) + " |",
        "|---|---|---|" + "---|" * len(usados)]
    for (fuente, serie), n in sorted(por_serie.items()):
        lineas.append(f"| {fuente} | {serie} | {n.total()} | " + " | ".join(str(n[e] or "–") for e in usados) + " |")
    lineas += ["", "## Días con incidencias", "", "| Fuente | Serie | Estado | Días | Nota |", "|---|---|---|---|---|"]
    for (fuente, serie, estado, nota), dias in sorted(incidencias.items()):
        lineas.append(f"| {fuente} | {serie} | {estado} | {tramos(dias)} | {nota} |")
    return "\n".join(lineas) + "\n"


def main():
    hoy = date.fromisoformat((MUESTRA / "fecha.txt").read_text().strip())
    indice = json.loads((MUESTRA / "indice.json").read_text())
    celdas = matriz(indice, lambda f: (MUESTRA / f).read_bytes(), hoy)
    Path("datos/cobertura").mkdir(parents=True, exist_ok=True)
    Path("datos/cobertura/muestra.csv").write_text(c.a_csv(celdas), encoding="utf-8")
    Path("docs/cobertura.md").write_text(resumen(celdas, hoy), encoding="utf-8")
    print(resumen(celdas, hoy))


if __name__ == "__main__":
    main()
