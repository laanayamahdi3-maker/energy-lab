"""Crea la matriz de cobertura del historial a partir del almacén. No usa internet.

    python cobertura.py

Escribe datos/cobertura/historial.csv (un estado por fuente, serie y día) y
docs/cobertura.md (el resumen).
"""

from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

from catalogo import almacen
from comprobar import cobertura as c
from comun.esquema import ErrorDatos
from fuentes.omie import sesiones
from fuentes.tiempo import PUNTOS, VARIABLES
from historial import INICIO, INICIO_TIEMPO, dias, tramos_tiempo
from normalizar import gas

NOMBRES_TIEMPO = {"wind_speed_100m_previous_day2": "Viento, 2 días antes",
                  "shortwave_radiation_previous_day2": "Radiación solar, 2 días antes"}


def matriz(almacenes, hoy):
    """{(fuente, serie, día): Celda} de todo lo que debería haber hasta hoy."""
    celdas, vigentes = {}, {n: a.vigentes() for n, a in almacenes.items()}

    def abrir(fuente, clave):
        """(entrada del manifiesto, contenido, celda si no hay fichero)."""
        entrada = vigentes[fuente].get(clave)
        if entrada:
            return entrada, almacenes[fuente].contenido(entrada), None
        d = almacenes[fuente].sin_fichero.get(clave, {"estado": "error", "detalle": "sin descargar"})
        return None, None, lambda dia: c.sin_fichero(d["estado"], d["detalle"], dia, hoy)

    for dia in dias(INICIO, hoy):
        previstas = [("Mercado diario", f"marginalpdbc_{dia:%Y%m%d}", 0),
                     ("Mercado continuo", f"precios_pibcic_{dia:%Y%m%d}", None)]
        previstas += [(f"Subasta intradiaria {s}", f"marginalpibc_{dia:%Y%m%d}{s:02d}", s) for s in sesiones(dia)]
        for serie, clave, sesion in previstas:
            entrada, contenido, falta = abrir("omie", clave)
            if falta:  # todo menos el mercado diario puede salir al día siguiente
                celda = falta(dia if sesion == 0 else dia + timedelta(days=1))
            else:
                celda = c.continuo(contenido, dia) if sesion is None else c.subasta(entrada["nombre"], contenido, dia, sesion)
                version = entrada["nombre"].rsplit(".", 1)[-1]
                if version != "1":
                    celda = celda._replace(nota="; ".join(filter(None, [celda.nota, f"versión {version}: OMIE lo corrigió"])))
            celdas["OMIE", serie, dia] = celda

    for anio in range(INICIO.year, hoy.year + 1):
        del_anio = dias(date(anio, 1, 1), min(date(anio, 12, 31), hoy))
        entrada, contenido, falta = abrir("gas", str(anio))
        try:
            nuevas = ({d: falta(d) for d in del_anio} if falta else
                      c.por_dias([f.fecha_mercado for f in gas.leer("", contenido)[0]], del_anio, hoy))
        except ErrorDatos as e:
            nuevas = {d: c.Celda("formato desconocido", nota=str(e)) for d in del_anio}
        celdas.update({("MIBGAS", "Gas, precio medio diario", d): celda for d, celda in nuevas.items()})

    for clave, desde, hasta in tramos_tiempo(hoy):
        entrada, contenido, falta = abrir("tiempo", clave)
        nuevas = ({(d, v): falta(d) for d in dias(desde, hasta) for v in VARIABLES} if falta
                  else c.tiempo(contenido, PUNTOS, VARIABLES, dias(desde, hasta)))
        for (dia, v), celda in nuevas.items():
            celdas["Open-Meteo", NOMBRES_TIEMPO[v], dia] = celda

    if vigentes.get("pronostico"):
        capturas = [date.fromisoformat(e["descargado_utc"][:10]) for e in vigentes["pronostico"].values()]
        for dia in dias(min(capturas), hoy):
            fallo = almacenes["pronostico"].sin_fichero.get(str(dia))
            celdas["Open-Meteo", "Previsión del momento", dia] = (
                c.Celda("disponible", 1, 1) if dia in capturas else
                c.sin_fichero("error", fallo["detalle"], dia, hoy) if fallo else c.sin_fichero("no_existe", "", dia, hoy))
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
        "# Matriz de cobertura del historial", "",
        f"Desde el {INICIO} hasta el {hoy}; las previsiones, desde el {INICIO_TIEMPO}. Los números son días. "
        "El detalle de cada día está en [historial.csv](../datos/cobertura/historial.csv).", "",
        "Red Eléctrica no está: sus datos no se publican hasta aclarar las condiciones. En la prueba de "
        "7 meses estaban completos.", "",
        "Este fichero lo crea `cobertura.py`; no lo edites a mano.", "",
        "| Fuente | Serie | Días | " + " | ".join(e.capitalize() for e in usados) + " |",
        "|---|---|---|" + "---|" * len(usados)]
    for (fuente, serie), n in sorted(por_serie.items()):
        lineas.append(f"| {fuente} | {serie} | {n.total()} | " + " | ".join(str(n[e] or "–") for e in usados) + " |")
    lineas += ["", "## Días con incidencias", "", "| Fuente | Serie | Estado | Días | Nota |", "|---|---|---|---|---|"]
    for (fuente, serie, estado, nota), dias in sorted(incidencias.items()):
        lineas.append(f"| {fuente} | {serie} | {estado} | {tramos(dias)} | {nota} |")
    return "\n".join(lineas) + "\n"


def crear():
    """Escribe la matriz y devuelve el resumen."""
    almacenes = {n: almacen(n) for n in ("omie", "gas", "tiempo", "pronostico")}
    # El día de la última descarga, para que repetirlo dé siempre lo mismo
    hoy = date.fromisoformat(max(
        momento for a in almacenes.values()
        for momento in [*(e["descargado_utc"] for e in a.manifiesto),
                        *(e["consultado_utc"] for e in a.sin_fichero.values())])[:10])
    celdas = matriz(almacenes, hoy)
    Path("datos/cobertura").mkdir(parents=True, exist_ok=True)
    Path("datos/cobertura/historial.csv").write_text(c.a_csv(celdas), encoding="utf-8")
    texto = resumen(celdas, hoy)
    Path("docs/cobertura.md").write_text(texto, encoding="utf-8")
    return texto


if __name__ == "__main__":
    print(crear())
