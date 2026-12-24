"""Qué días se prueban de cada fuente antes de descargar todo el historial."""

from datetime import date, timedelta

# Tres meses completos: formato antiguo, paso del intradiario a cuartos y paso del diario
MESES = [(2024, 1), (2025, 3), (2025, 10)]
SUELTOS = [
    date(2024, 3, 31), date(2024, 10, 27), date(2026, 3, 29), date(2026, 10, 25),  # cambios de hora
    *(date(2024, 6, d) for d in range(12, 17)),  # de 6 a 3 subastas intradiarias
    date(2025, 9, 30), date(2025, 11, 27),  # víspera de los cuartos; día corregido por OMIE
    date(2026, 9, 22), date(2026, 9, 23),  # cambio de columnas del mercado continuo
]
ANIOS_GAS = (2024, 2025, 2026)
PRIMER_DIA_3_SUBASTAS = date(2024, 6, 14)


def dias_del_mes(anio, mes):
    dia = date(anio, mes, 1)
    while dia.month == mes:
        yield dia
        dia += timedelta(days=1)


def dias_omie(hoy):
    """Los tres meses, los días sueltos y desde hace 5 días hasta pasado mañana."""
    recientes = [hoy + timedelta(days=n) for n in range(-5, 3)]
    return sorted({*(d for m in MESES for d in dias_del_mes(*m)), *SUELTOS, *recientes})


def sesiones(dia):
    """Subastas intradiarias de ese día: 6 hasta el 13 de junio de 2024 y 3 después."""
    return range(1, 7) if dia < PRIMER_DIA_3_SUBASTAS else range(1, 4)


def meses_ree(hoy):
    return [*MESES, (2024, 3), (2024, 10), (2026, 3), (hoy.year, hoy.month)]


def tramos_tiempo():
    """Tramos de 14 días como máximo: es lo que Open-Meteo cuenta como una llamada."""
    tramos = [(date(2024, 3, 1), date(2024, 3, 14)), (date(2024, 3, 15), date(2024, 3, 28))]
    for anio, mes in MESES:
        dias = list(dias_del_mes(anio, mes))
        tramos += [(dias[i], dias[min(i + 13, len(dias) - 1)]) for i in range(0, len(dias), 14)]
    return tramos
