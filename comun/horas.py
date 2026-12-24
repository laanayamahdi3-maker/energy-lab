"""Convierte «día de mercado + número de periodo» en un intervalo exacto en UTC.

La hora local de España se repite o se salta una hora dos veces al año, así que
todos los cálculos se hacen en UTC. La hora local solo sirve para saber cuándo
empieza cada día.
"""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

ZONA = ZoneInfo("Europe/Madrid")
UTC = timezone.utc

# Primer día de entrega con periodos de 15 minutos. Antes eran de 60.
# Comprobado con los ficheros de OMIE que hay en tests/muestras/omie.
INICIO_CUARTOS = {
    "diario": date(2025, 10, 1),
    "intradiario": date(2025, 3, 19),
}
HORA_DIA_GAS = 6  # el día de gas va de las 06:00 a las 06:00 del día siguiente


def medianoche_utc(dia, hora=0):
    """Instante UTC en que empieza el día local (o el día de gas, con hora=6)."""
    return datetime.combine(dia, time(hora), tzinfo=ZONA).astimezone(UTC)


def duracion_min(mercado, dia):
    """Minutos de cada periodo. Depende del mercado y la fecha, no del número de líneas."""
    if mercado not in INICIO_CUARTOS:
        raise ValueError(f"mercado desconocido: {mercado!r}")
    return 15 if dia >= INICIO_CUARTOS[mercado] else 60


def periodos_del_dia(dia, minutos):
    """Cuántos periodos tiene el día: 23, 24 o 25 horas; 92, 96 o 100 cuartos."""
    duracion = medianoche_utc(dia + timedelta(days=1)) - medianoche_utc(dia)
    return int(duracion / timedelta(minutes=minutos))


def intervalo_periodo(dia, periodo, minutos):
    """(inicio, fin) en UTC del periodo, que empieza a contar en 1. El fin no se incluye."""
    total = periodos_del_dia(dia, minutos)
    if not 1 <= periodo <= total:
        raise ValueError(f"el {dia} tiene {total} periodos de {minutos} min; no existe el {periodo}")
    inicio = medianoche_utc(dia) + timedelta(minutes=minutos * (periodo - 1))
    return inicio, inicio + timedelta(minutes=minutos)


def intervalo_dia(dia, hora=0):
    """(inicio, fin) en UTC de un dato diario. Para el gas, hora=HORA_DIA_GAS."""
    return medianoche_utc(dia, hora), medianoche_utc(dia + timedelta(days=1), hora)
