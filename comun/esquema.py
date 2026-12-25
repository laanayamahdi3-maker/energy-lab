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

UNIDADES = {
    "precio": "EUR/MWh", "precio_max": "EUR/MWh", "precio_min": "EUR/MWh", "precio_medio": "EUR/MWh",
    "demanda": "MWh", "viento_100m": "km/h", "radiacion_solar": "W/m2",
}


def unidad(variable):
    return "MWh" if variable.startswith("generacion_") else UNIDADES.get(variable)


class ErrorDatos(ValueError):
    """Los datos no cumplen el esquema: no se deben guardar."""


class FicheroVacio(ErrorDatos):
    """El fichero es correcto pero la fuente lo publicó sin ningún dato."""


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

    # No puede haber dos filas con la misma clave
    CLAVE = ("fuente", "mercado", "sesion", "zona", "variable", "inicio_utc", "fecha_sesion")

    def __post_init__(self):
        for nombre in ("inicio_utc", "fin_utc"):
            if getattr(self, nombre).utcoffset() != timedelta(0):
                raise ErrorDatos(f"{nombre} debe estar en UTC")
        if self.duracion_min <= 0 or self.fin_utc - self.inicio_utc != timedelta(minutes=self.duracion_min):
            raise ErrorDatos("la duración no coincide con el inicio y el fin")
        _comprobar_comunes(self)

    @property
    def serie(self):
        return (self.fuente, self.mercado, self.sesion, self.zona, self.variable)

    @property
    def clave(self):
        return tuple(getattr(self, c) for c in self.CLAVE)


@dataclass(frozen=True)
class Prevision:
    """Una previsión del tiempo: qué se esperaba, para cuándo y desde cuándo se sabía."""
    valido_utc: datetime
    agregacion: str  # "instante" o "media de la hora anterior"
    emision_utc: datetime
    emision_tipo: str  # "real" o "inferida"
    disponible_utc: datetime  # hora real de descarga, o estimación prudente si es inferida
    horizonte_h: int
    modelo: str
    punto: str
    variable: str
    valor: float
    unidad: str
    apto_backtesting: str  # "sí", "no" o "sin confirmar"
    fuente: str
    original_sha256: str

    CLAVE = ("fuente", "modelo", "punto", "variable", "horizonte_h", "valido_utc")

    def __post_init__(self):
        for nombre in ("valido_utc", "emision_utc", "disponible_utc"):
            if getattr(self, nombre).utcoffset() != timedelta(0):
                raise ErrorDatos(f"{nombre} debe estar en UTC")
        if not self.emision_utc <= self.disponible_utc < self.valido_utc:
            raise ErrorDatos("una previsión debe estar disponible antes de la hora que predice")
        if self.apto_backtesting not in ("sí", "no", "sin confirmar"):
            raise ErrorDatos(f"apto_backtesting no válido: {self.apto_backtesting!r}")
        _comprobar_comunes(self)

    @property
    def clave(self):
        return tuple(getattr(self, c) for c in self.CLAVE)


def _comprobar_comunes(fila):
    if not math.isfinite(fila.valor):
        raise ErrorDatos("el valor no es un número")
    if unidad(fila.variable) != fila.unidad:
        raise ErrorDatos(f"unidad {fila.unidad!r} no válida para {fila.variable!r}")
    if not re.fullmatch(r"[0-9a-f]{64}", fila.original_sha256):
        raise ErrorDatos("falta la huella SHA-256 del fichero original")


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
    nombres = [c.name for c in fields(filas[0] if filas else Fila)]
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
