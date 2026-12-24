"""El esquema común: cada fila es un valor en un intervalo de tiempo UTC.

Todas las fuentes acaban en este formato. La explicación de cada campo está en
docs/esquema-temporal.md.
"""

import csv
import io
import math
import re
from dataclasses import dataclass, fields
from datetime import date, datetime, timedelta, timezone

UNIDADES = {"precio": "EUR/MWh"}  # se ampliará con cada fuente nueva


class ErrorDatos(ValueError):
    """Los datos no cumplen el esquema: no se deben guardar."""


@dataclass(frozen=True)
class Fila:
    inicio_utc: datetime
    fin_utc: datetime
    duracion_min: int
    fecha_mercado: date
    periodo_original: int
    mercado: str
    sesion: int  # 0 si el mercado no tiene sesiones
    fecha_sesion: date  # día al que pertenece la subasta; casi siempre igual a fecha_mercado
    zona: str
    variable: str
    valor: float
    unidad: str
    fuente: str
    original_sha256: str

    def __post_init__(self):
        for nombre in ("inicio_utc", "fin_utc"):
            if getattr(self, nombre).utcoffset() != timedelta(0):
                raise ErrorDatos(f"{nombre} debe estar en UTC")
        if self.duracion_min <= 0 or self.fin_utc - self.inicio_utc != timedelta(minutes=self.duracion_min):
            raise ErrorDatos("la duración no coincide con el inicio y el fin")
        if not math.isfinite(self.valor):
            raise ErrorDatos("el valor no es un número")
        if UNIDADES.get(self.variable) != self.unidad:
            raise ErrorDatos(f"unidad {self.unidad!r} no válida para {self.variable!r}")
        if not re.fullmatch(r"[0-9a-f]{64}", self.original_sha256):
            raise ErrorDatos("falta la huella SHA-256 del fichero original")

    @property
    def serie(self):
        return (self.fuente, self.mercado, self.sesion, self.zona, self.variable)

    @property
    def clave(self):
        """No puede haber dos filas con la misma clave."""
        return (*self.serie, self.inicio_utc, self.fecha_sesion)


def sin_duplicados(filas):
    """(filas ordenadas, número de repetidas descartadas).

    Una fila repetida con el mismo valor se descarta. Con un valor distinto es un
    error: no se puede saber cuál es la buena.
    """
    unicas, repetidas = {}, 0
    for f in filas:
        anterior = unicas.setdefault(f.clave, f)
        if anterior is f:
            continue
        if anterior != f:
            raise ErrorDatos(f"dos filas distintas para {f.clave}: {anterior.valor} y {f.valor}")
        repetidas += 1
    return sorted(unicas.values(), key=lambda f: f.clave), repetidas


def huecos(filas):
    """[(fin, inicio siguiente)] de los huecos entre filas de cada serie. Un solape es un error."""
    encontrados, anterior = [], None
    for f in sorted(filas, key=lambda f: f.clave):
        if anterior is not None and anterior.serie == f.serie:
            if (f.inicio_utc, f.fin_utc) == (anterior.inicio_utc, anterior.fin_utc):
                continue  # la misma hora en dos subastas de días distintos
            if f.inicio_utc < anterior.fin_utc:
                raise ErrorDatos(f"dos periodos se solapan en {f.inicio_utc}")
            if f.inicio_utc > anterior.fin_utc:
                encontrados.append((anterior.fin_utc, f.inicio_utc))
        anterior = f
    return encontrados


def a_csv(filas):
    """Texto CSV. Las mismas filas dan siempre el mismo texto, en cualquier orden."""
    filas, _ = sin_duplicados(filas)
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    nombres = [c.name for c in fields(Fila)]
    escritor.writerow(nombres)
    for f in filas:
        escritor.writerow([_texto(getattr(f, n)) for n in nombres])
    return salida.getvalue()


def desde_csv(texto):
    """Las filas de un CSV creado con a_csv."""
    return [Fila(
        inicio_utc=_instante(d["inicio_utc"]), fin_utc=_instante(d["fin_utc"]),
        duracion_min=int(d["duracion_min"]), fecha_mercado=date.fromisoformat(d["fecha_mercado"]),
        periodo_original=int(d["periodo_original"]), mercado=d["mercado"], sesion=int(d["sesion"]),
        fecha_sesion=date.fromisoformat(d["fecha_sesion"]), zona=d["zona"], variable=d["variable"], valor=float(d["valor"]), unidad=d["unidad"],
        fuente=d["fuente"], original_sha256=d["original_sha256"],
    ) for d in csv.DictReader(io.StringIO(texto))]


def _texto(v):
    return v.strftime("%Y-%m-%dT%H:%MZ") if isinstance(v, datetime) else str(v)


def _instante(texto):
    return datetime.strptime(texto, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
