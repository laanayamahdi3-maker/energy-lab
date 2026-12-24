"""Guarda los ficheros originales y crea a partir de ellos los datos normalizados.

    originales/     lo que se descargó, sin tocar
    manifiesto/     de dónde salió cada fichero, cuándo y con qué huella
    normalizados/   el esquema común; se puede borrar y volver a crear
    cambios/        valores que una fuente corrigió: el de antes y el de ahora

Repetir una operación con los mismos ficheros no cambia nada.
"""

import csv
import hashlib
import io
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from comun.esquema import ErrorDatos, FicheroVacio, a_csv

MANIFIESTO = ("clave", "nombre", "fichero", "estado", "motivo", "datos", "bytes", "sha256", "descargado_utc", "url")
SIN_FICHERO = ("clave", "estado", "detalle", "consultado_utc")
CAMBIOS = ("detectado_utc", "serie", "clave", "valor_anterior", "valor_nuevo", "sha256_anterior", "sha256_nuevo")
MARCA = "__"  # separa el nombre de la huella cuando la fuente cambia un fichero sin cambiarle el nombre


@dataclass(frozen=True)
class Fuente:
    nombre: str  # carpeta
    leer: Callable  # (nombre, bytes) -> (filas, repetidas)
    particion: Callable  # fila -> "serie/AAAA-MM"
    esencia: Callable = lambda contenido: contenido  # quita lo que cambia en cada descarga sin ser un dato
    version: Callable = lambda nombre: 0
    contar: Callable = len  # cuántos datos traen unas filas, para detectar ficheros recortados


def _leer_csv(ruta):
    if not ruta.exists():
        return []
    with ruta.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _texto_csv(columnas, filas):
    salida = io.StringIO()
    escritor = csv.DictWriter(salida, columnas, lineterminator="\n")
    escritor.writeheader()
    escritor.writerows(filas)
    return salida.getvalue()


def escribir(ruta, datos):
    """Escribe solo si cambia, y de golpe: un corte a medias no deja el fichero roto."""
    datos = datos.encode() if isinstance(datos, str) else datos
    if ruta.exists() and ruta.read_bytes() == datos:
        return False
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(ruta.name + ".tmp")
    temporal.write_bytes(datos)
    temporal.replace(ruta)
    return True


class Almacen:
    def __init__(self, raiz, fuente):
        self.fuente, self.raiz = fuente, Path(raiz)
        self.originales = self.raiz / "originales" / fuente.nombre
        self.normalizados = self.raiz / "normalizados" / fuente.nombre
        self.ruta_manifiesto = self.raiz / "manifiesto" / f"{fuente.nombre}.csv"
        self.ruta_cambios = self.raiz / "cambios" / f"{fuente.nombre}.csv"
        self.manifiesto = _leer_csv(self.ruta_manifiesto)
        # Lo que se pidió y no llegó: «no_existe» en la fuente o «error» al descargar
        self.ruta_sin_fichero = self.raiz / "manifiesto" / "sin_fichero" / f"{fuente.nombre}.csv"
        self.sin_fichero = {e["clave"]: e for e in _leer_csv(self.ruta_sin_fichero)}

    def vigentes(self):
        """La última entrada válida de cada clave."""
        return {e["clave"]: e for e in self.manifiesto if e["estado"] in ("aceptado", "vacío")}

    def contenido(self, entrada):
        datos = (self.originales / entrada["fichero"]).read_bytes()
        if hashlib.sha256(datos).hexdigest() != entrada["sha256"]:
            raise ErrorDatos(f"el original {entrada['fichero']} se ha modificado después de descargarlo")
        return datos

    def guardar(self, clave, nombre, contenido, descargado_utc, url, carpeta=""):
        """Guarda un original si aporta algo. Devuelve «nuevo», «cambiado», «igual» o «rechazado».

        Un fichero que no se entiende, que trae menos datos que el que ya había o que
        es una versión anterior se anota como rechazado y no sustituye al bueno.
        """
        huella = hashlib.sha256(contenido).hexdigest()
        anterior = self.vigentes().get(clave)
        if anterior and (huella == anterior["sha256"] or nombre == anterior["nombre"]
                         and self.fuente.esencia(contenido) == self.fuente.esencia(self.contenido(anterior))):
            return "igual"
        # Un rechazo anterior del mismo fichero se vuelve a evaluar: el lector puede haber mejorado
        self.manifiesto = [e for e in self.manifiesto if (e["clave"], e["sha256"], e["estado"]) != (clave, huella, "rechazado")]
        estado, motivo, datos = "aceptado", "", 0
        try:
            filas, repetidas = self.fuente.leer(nombre, contenido)
            datos = self.fuente.contar(filas)
            motivo = f"{repetidas} filas repetidas" if repetidas else ""
        except FicheroVacio as e:
            estado, motivo = "vacío", str(e)
        except ErrorDatos as e:
            estado, motivo = "rechazado", str(e)
        if anterior and estado != "rechazado":
            if self.fuente.version(nombre) < self.fuente.version(anterior["nombre"]):
                estado, motivo = "rechazado", f"versión anterior a {anterior['nombre']}"
            elif datos < int(anterior["datos"]):
                estado, motivo = "rechazado", f"trae {datos} datos y ya había {anterior['datos']}"

        fichero = ""
        if estado != "rechazado":
            ruta = self.originales / carpeta / nombre
            if ruta.exists() and ruta.read_bytes() != contenido:
                ruta = ruta.with_name(f"{ruta.stem}{MARCA}{huella[:8]}{ruta.suffix}")
            escribir(ruta, contenido)
            fichero = ruta.relative_to(self.originales).as_posix()
        self.manifiesto.append(dict(zip(MANIFIESTO, (clave, nombre, fichero, estado, motivo, str(datos),
                                                     str(len(contenido)), huella, descargado_utc, url))))
        return "rechazado" if estado == "rechazado" else "cambiado" if anterior else "nuevo"

    def archivar(self, clave, nombre, contenido, descargado_utc, url):
        """Conserva un fichero de respaldo del que no salen datos directamente. No sustituye uno que ya esté."""
        ruta = self.originales / nombre
        if ruta.exists():
            return
        escribir(ruta, contenido)
        self.manifiesto.append(dict(zip(MANIFIESTO, (clave, ruta.name, nombre, "respaldo", "", "0", str(len(contenido)),
                                                     hashlib.sha256(contenido).hexdigest(), descargado_utc, url))))

    def cerrar(self):
        """Escribe el manifiesto. Las entradas de una misma clave conservan su orden."""
        self.manifiesto.sort(key=lambda e: e["clave"])
        if self.sin_fichero or self.ruta_sin_fichero.exists():
            escribir(self.ruta_sin_fichero, _texto_csv(SIN_FICHERO, [e for _, e in sorted(self.sin_fichero.items())]))
        return escribir(self.ruta_manifiesto, _texto_csv(MANIFIESTO, self.manifiesto))

    def normalizar(self):
        """Vuelve a crear todos los datos normalizados. Devuelve (ficheros escritos, cambios anotados)."""
        partes, vigentes = defaultdict(list), self.vigentes()
        for entrada in vigentes.values():
            if entrada["estado"] == "aceptado":
                for f in self.fuente.leer(entrada["nombre"], self.contenido(entrada))[0]:
                    partes[self.fuente.particion(f)].append(f)
        fechas = {e["sha256"]: e["descargado_utc"] for e in self.manifiesto}
        ultima = max(fechas.values(), default="")

        nuevos, cambios = {}, []
        for parte, filas in sorted(partes.items()):
            ruta = self.normalizados / f"{parte}.csv"
            nuevos[ruta] = a_csv(filas)
            antes = _por_clave(_leer_csv(ruta), filas[0].CLAVE)
            if antes:
                ahora = _por_clave(csv.DictReader(io.StringIO(nuevos[ruta])), filas[0].CLAVE)
                for clave, a in antes.items():
                    b = ahora.get(clave, {"valor": "", "original_sha256": ""})
                    if a["valor"] != b["valor"]:
                        cambios.append(dict(zip(CAMBIOS, (
                            fechas.get(b["original_sha256"], ultima), parte.split("/")[0], " | ".join(clave), a["valor"],
                            b["valor"], a["original_sha256"], b["original_sha256"]))))
        sobran = set(self.normalizados.rglob("*.csv")) - set(nuevos)
        if sobran:
            raise ErrorDatos(f"hay datos normalizados sin original: {sorted(p.name for p in sobran)}")

        # Primero el registro: si algo se corta después, el cambio ya está anotado
        if cambios:
            registro = _leer_csv(self.ruta_cambios)
            registro += [c for c in cambios if c not in registro]
            escribir(self.ruta_cambios, _texto_csv(CAMBIOS, registro))
        return sum(escribir(ruta, texto) for ruta, texto in nuevos.items()), len(cambios)


def _por_clave(filas, columnas):
    return {tuple(f[c] for c in columnas): f for f in filas}


def version_omie(nombre):
    return int(re.search(r"\.(\d+)$", nombre)[1])
