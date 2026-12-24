"""Cambios de hora, paso a cuartos de hora y día de gas."""
from datetime import date, datetime, timedelta, timezone

import pytest

from comun import horas


def utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


@pytest.mark.parametrize("dia, en_horas, en_cuartos", [
    (date(2026, 3, 29), 23, 92),
    (date(2026, 7, 1), 24, 96),
    (date(2025, 10, 26), 25, 100),
])
def test_periodos_del_dia(dia, en_horas, en_cuartos):
    assert horas.periodos_del_dia(dia, 60) == en_horas
    assert horas.periodos_del_dia(dia, 15) == en_cuartos


def test_empieza_a_medianoche_de_madrid():
    assert horas.intervalo_periodo(date(2026, 1, 15), 1, 60) == (utc(2026, 1, 14, 23), utc(2026, 1, 15, 0))
    assert horas.intervalo_periodo(date(2026, 7, 1), 1, 60) == (utc(2026, 6, 30, 22), utc(2026, 6, 30, 23))


def test_la_hora_repetida_de_octubre_son_dos_instantes_distintos():
    dia = date(2024, 10, 27)
    tercera, _ = horas.intervalo_periodo(dia, 3, 60)
    cuarta, _ = horas.intervalo_periodo(dia, 4, 60)
    assert tercera.astimezone(horas.ZONA).hour == cuarta.astimezone(horas.ZONA).hour == 2
    assert cuarta - tercera == timedelta(hours=1)


def test_en_marzo_se_salta_de_la_1_a_las_3():
    inicio, _ = horas.intervalo_periodo(date(2024, 3, 31), 3, 60)
    assert inicio.astimezone(horas.ZONA).hour == 3


@pytest.mark.parametrize("dia", [date(2026, 3, 29), date(2026, 7, 1), date(2025, 10, 26)])
@pytest.mark.parametrize("minutos", [15, 60])
def test_los_periodos_cubren_el_dia_sin_huecos(dia, minutos):
    tramos = [horas.intervalo_periodo(dia, p, minutos)
              for p in range(1, horas.periodos_del_dia(dia, minutos) + 1)]
    assert all(a[1] == b[0] for a, b in zip(tramos, tramos[1:]))
    assert (tramos[0][0], tramos[-1][1]) == horas.intervalo_dia(dia)


@pytest.mark.parametrize("periodo", [0, -1, 24])
def test_periodo_que_no_existe(periodo):
    with pytest.raises(ValueError):
        horas.intervalo_periodo(date(2024, 3, 31), periodo, 60)  # día de 23 horas


def test_paso_a_cuartos_de_hora():
    assert horas.duracion_min("diario", date(2025, 9, 30)) == 60
    assert horas.duracion_min("diario", date(2025, 10, 1)) == 15
    assert horas.duracion_min("intradiario", date(2025, 3, 18)) == 60
    assert horas.duracion_min("intradiario", date(2025, 3, 19)) == 15
    with pytest.raises(ValueError):
        horas.duracion_min("otro", date(2025, 1, 1))


def test_el_dia_de_gas_empieza_a_las_seis():
    inicio, fin = horas.intervalo_dia(date(2026, 1, 15), horas.HORA_DIA_GAS)
    assert (inicio, fin) == (utc(2026, 1, 15, 5), utc(2026, 1, 16, 5))
    inicio, fin = horas.intervalo_dia(date(2024, 10, 26), horas.HORA_DIA_GAS)
    assert fin - inicio == timedelta(hours=25)  # incluye la madrugada del cambio de hora
