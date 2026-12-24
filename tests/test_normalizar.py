"""Lectores del mercado continuo, Red Eléctrica, gas y previsiones del tiempo."""
import csv
import io
import json
from datetime import date, datetime, timedelta, timezone

import openpyxl
import pytest

from comun.esquema import ErrorDatos, FicheroVacio, huecos
from comun.horas import intervalo_dia
from fuentes.tiempo import PUNTOS
from normalizar import gas, omie, ree, tiempo


@pytest.mark.parametrize("nombre, minutos, periodos", [
    ("precios_pibcic_20250318.1", 60, 24), ("precios_pibcic_20250319.1", 15, 96), ("precios_pibcic_20261223.1", 15, 96)])
def test_continuo_real(muestra, nombre, minutos, periodos):
    filas, repetidas = omie.leer_continuo(nombre, muestra(nombre))
    espana = [f for f in filas if f.zona == "ES"]
    assert (len(espana), repetidas) == (periodos * 3, 0)
    assert {f.duracion_min for f in filas} == {minutos}
    assert huecos(espana) == []


def test_continuo_sin_negociacion_no_inventa_un_cero(muestra):
    filas, _ = omie.leer_continuo("precios_pibcic_20261223.1", muestra("precios_pibcic_20261223.1"))
    assert [f for f in filas if f.zona == "PT" and f.periodo_original == 1] == []
    primera = {f.variable: f.valor for f in filas if f.zona == "ES" and f.periodo_original == 1}
    assert primera == {"precio_max": 168.1, "precio_min": 148.7, "precio_medio": 160.29}


def test_continuo_cortado(muestra):
    contenido = b"".join(muestra("precios_pibcic_20261223.1").splitlines(keepends=True)[:50])
    with pytest.raises(ErrorDatos):
        omie.leer_continuo("precios_pibcic_20261223.1", contenido)


def test_continuo_con_punto_de_miles(muestra):
    contenido = muestra("precios_pibcic_20250319.1").replace(b"2025;3;19;1;46,00;0;0;26,78;", b"2025;3;19;1;4.841,69;0;0;-1.195,88;")
    filas, _ = omie.leer_continuo("precios_pibcic_20250319.1", contenido)
    assert [f.valor for f in filas if f.periodo_original == 1 and f.variable != "precio_medio"] == [4841.69, -1195.88]


@pytest.mark.parametrize("texto", ["1.234", "12.34", "1,234.5", "", "1.23,4", "nan"])
def test_numeros_ambiguos_se_rechazan(texto):
    with pytest.raises(ValueError):
        omie._numero(texto)


def respuesta_ree(tipo, valores):
    return json.dumps({"data": {}, "included": [{"type": tipo, "attributes": {"values": [
        {"value": v, "datetime": d} for d, v in valores]}}]}).encode()


def test_ree_dia_de_25_horas_y_dia_sin_valor():
    filas, _ = ree.leer("", respuesta_ree("Turbina de vapor", [
        ("2025-10-26T00:00:00.000+02:00", 10.5), ("2025-10-27T00:00:00.000+01:00", None)]))
    assert [(f.variable, f.valor, f.unidad, f.duracion_min) for f in filas] == [
        ("generacion_turbina_de_vapor", 10.5, "MWh", 1500)]
    assert (filas[0].inicio_utc, filas[0].fin_utc) == intervalo_dia(date(2025, 10, 26))


@pytest.mark.parametrize("nombre, esperado", [
    ("Demanda", "demanda"), ("Generación total", "generacion_total"), ("Eólica", "generacion_eolica"), ("Fuel + Gas", "generacion_fuel_gas")])
def test_nombres_de_ree(nombre, esperado):
    assert ree.variable(nombre) == esperado


@pytest.mark.parametrize("contenido", [b"<html>", b"{}", b'{"included": []}', b'{"included": [{"type": "Demanda"}]}'])
def test_ree_rechaza_respuestas_raras(contenido):
    with pytest.raises(ErrorDatos):
        ree.leer("", contenido)


def excel(filas):
    libro = openpyxl.Workbook()
    libro.active.title = gas.HOJA
    libro.active.append(["Delivery day", "Otra\n[EUR/MWh]", gas.COLUMNA + "\n[EUR/MWh]"])
    for f in filas:
        libro.active.append(f)
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


def test_gas_la_hoja_es_una_copia_literal_y_el_dia_empieza_a_las_seis():
    hoja = gas.hoja(excel([[datetime(2026, 1, 15), 1.5, 30.25], [datetime(2026, 1, 16), 2.5, None], [None, None, None]]))
    assert list(csv.reader(io.StringIO(hoja.decode())))[1:] == [["2026-01-15T00:00:00", "1.5", "30.25"], ["2026-01-16T00:00:00", "2.5", ""]]
    filas, _ = gas.leer("", hoja)
    assert [(f.valor, f.inicio_utc) for f in filas] == [(30.25, datetime(2026, 1, 15, 5, tzinfo=timezone.utc))]


def test_gas_rechaza_lo_que_no_entiende():
    with pytest.raises(ErrorDatos):
        gas.hoja(b"<html>")
    for texto in (b"", b"Delivery day,Otra\n", f"Delivery day,{gas.COLUMNA}\n2026-01-15,caro\n".encode()):
        with pytest.raises(ErrorDatos):
            gas.leer("", texto)


def respuesta_tiempo(horas, valor=1.0, unidad="km/h"):
    lugar = {"utc_offset_seconds": 0,
             "hourly_units": {"wind_speed_100m_previous_day2": unidad, "shortwave_radiation_previous_day2": "W/m²"},
             "hourly": {"time": horas, "wind_speed_100m_previous_day2": [valor] * len(horas),
                        "shortwave_radiation_previous_day2": [valor] * len(horas)}}
    return json.dumps([lugar] * len(PUNTOS)).encode()


@pytest.mark.parametrize("dia", ["2024-03-31", "2024-10-27", "2025-07-01", "2026-01-15"])
def test_las_previsiones_se_conocian_antes_de_cerrar_el_mercado(dia):
    filas, _ = tiempo.leer("", respuesta_tiempo([f"{dia}T{h:02d}:00" for h in range(24)]))
    assert len(filas) == 24 * 2 * len(PUNTOS)
    for f in filas:
        assert f.disponible_utc <= tiempo.cierre_mercado(f.valido_utc, f.agregacion)
        assert f.valido_utc - f.emision_utc >= timedelta(hours=48)
        assert (f.emision_utc.hour % 6, f.emision_tipo, f.apto_backtesting) == (0, "inferida", "sí")


def test_cierre_del_mercado_de_una_hora():
    utc = timezone.utc
    # Las 22:00 UTC de julio son ya las 00:00 del día siguiente en Madrid
    assert tiempo.cierre_mercado(datetime(2025, 7, 1, 22, tzinfo=utc), "instante") == datetime(2025, 7, 1, 10, tzinfo=utc)
    # ...pero la media de la hora anterior todavía es del día 1
    assert tiempo.cierre_mercado(datetime(2025, 7, 1, 22, tzinfo=utc), "media de la hora anterior") == datetime(2025, 6, 30, 10, tzinfo=utc)


def test_tiempo_vacio_o_raro():
    with pytest.raises(FicheroVacio):
        tiempo.leer("", respuesta_tiempo(["2024-01-01T00:00"], None))
    for malo in (b'{"error": true}', b"[]", respuesta_tiempo(["2024-01-01T00:00"], unidad="m/s")):
        with pytest.raises(ErrorDatos) as e:
            tiempo.leer("", malo)
        assert e.type is ErrorDatos
