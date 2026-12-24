"""Reglas del esquema común: UTC, duplicados, huecos y CSV repetible."""
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone

import pytest

from comun.esquema import ErrorDatos, Fila, a_csv, desde_csv, huecos, sin_duplicados
from comun.horas import ZONA, intervalo_periodo


def fila(periodo=1, valor=50.0, **cambios):
    dia = date(2026, 7, 1)
    inicio, fin = intervalo_periodo(dia, periodo, 15)
    return replace(Fila(inicio, fin, 15, dia, periodo, "diario", 0, dia, "ES", "precio", valor,
                        "EUR/MWh", "OMIE", "a" * 64), **cambios)


@pytest.mark.parametrize("cambios", [
    {"inicio_utc": datetime(2026, 7, 1, 0, 0, tzinfo=ZONA)},  # hora local en vez de UTC
    {"inicio_utc": datetime(2026, 6, 30, 22, 0)},  # sin zona horaria
    {"duracion_min": 60},
    {"valor": float("nan")},
    {"unidad": "EUR/kWh"},
    {"original_sha256": ""},
])
def test_rechaza_filas_incorrectas(cambios):
    with pytest.raises(ErrorDatos):
        fila(**cambios)


def test_acepta_precios_negativos():
    assert fila(valor=-3.62).valor == -3.62


def test_duplicado_igual_se_descarta_y_se_cuenta():
    filas, repetidas = sin_duplicados([fila(2), fila(1), fila(2)])
    assert [f.periodo_original for f in filas] == [1, 2]
    assert repetidas == 1


def test_duplicado_con_otro_valor_es_un_error():
    with pytest.raises(ErrorDatos):
        sin_duplicados([fila(1, 50.0), fila(1, 51.0)])


def test_detecta_huecos():
    assert huecos([fila(1), fila(2), fila(3)]) == []
    assert huecos([fila(1), fila(4)]) == [(fila(1).fin_utc, fila(4).inicio_utc)]


def test_series_distintas_no_se_mezclan():
    assert huecos([fila(1), fila(1, zona="PT"), fila(1, mercado="intradiario", sesion=1)]) == []


def test_un_solape_es_un_error():
    hora = fila(1, fin_utc=fila(1).inicio_utc + timedelta(hours=1), duracion_min=60)
    with pytest.raises(ErrorDatos):
        huecos([hora, fila(2)])


def test_el_csv_es_siempre_igual_y_se_puede_volver_a_leer():
    filas = [fila(1, -3.62), fila(2, 0.1), fila(3)]
    texto = a_csv(filas)
    assert a_csv(reversed(filas)) == texto
    assert desde_csv(texto) == filas
    assert a_csv(desde_csv(texto)) == texto
    assert desde_csv(texto)[0].inicio_utc.tzinfo == timezone.utc
