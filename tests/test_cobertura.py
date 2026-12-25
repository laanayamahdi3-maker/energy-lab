"""Estados de la matriz de cobertura, con muestras de OMIE y respuestas inventadas de las demás fuentes."""
import json
from datetime import date, timedelta

import pytest

import catalogo
import cobertura as principal
from comprobar import cobertura as c
from comun.almacen import Almacen
from comun.esquema import ErrorDatos

HOY = date(2026, 12, 24)


@pytest.mark.parametrize("encontrados, repetidos, estado", [
    ([1, 2, 3], 0, "disponible"), ([1, 3], 0, "incompleta"), ([1, 2, 3], 1, "duplicada"), ([1, 2, 3, 4], 0, "formato desconocido"),
])
def test_comparar(encontrados, repetidos, estado):
    assert c.comparar(encontrados, [1, 2, 3], repetidos).estado == estado


def test_sin_fichero_distingue_fallo_ausencia_y_futuro():
    assert c.sin_fichero("error", "HTTP 429", date(2024, 1, 1), HOY) == c.Celda("error de descarga", nota="HTTP 429")
    assert c.sin_fichero("no_existe", "", date(2026, 12, 23), HOY).estado == "ausente"
    assert c.sin_fichero("no_existe", "", HOY, HOY).estado == "no publicada"


@pytest.mark.parametrize("nombre, dia, sesion, estado", [
    ("marginalpdbc_20251026.1", date(2025, 10, 26), 0, "disponible"),
    ("marginalpibc_2024011002.1", date(2024, 1, 10), 2, "disponible"),
    ("marginalpibc_2024033104.1", date(2024, 3, 31), 4, "disponible"),
    ("marginalpibc_2026070103.1", date(2026, 7, 1), 3, "disponible"),
    ("marginalpibc_2025100801.1", date(2025, 10, 8), 1, "vacía"),
])
def test_subastas_reales(muestra, nombre, dia, sesion, estado):
    assert c.subasta(nombre, muestra(nombre), dia, sesion).estado == estado


def test_subasta_con_problemas(muestra):
    nombre, dia = "marginalpdbc_20251001.1", date(2025, 10, 1)
    lineas = muestra(nombre).splitlines(keepends=True)
    assert c.subasta(nombre, b"".join(lineas[:5] + lineas[6:]), dia).nota == "faltan 1"
    assert c.subasta(nombre, b"".join(lineas[:5] + lineas[4:]), dia).estado == "duplicada"
    assert c.subasta(nombre, b"<html>", dia).estado == "formato desconocido"


@pytest.mark.parametrize("nombre, dia, periodos", [
    ("precios_pibcic_20250318.1", date(2025, 3, 18), 24),
    ("precios_pibcic_20250319.1", date(2025, 3, 19), 96),
    ("precios_pibcic_20261223.1", date(2026, 12, 23), 96),  # sin columnas de Marruecos
])
def test_continuo_real(muestra, nombre, dia, periodos):
    celda = c.continuo(muestra(nombre), dia)
    assert (celda.estado, celda.encontrados) == ("disponible", periodos)


def test_continuo_con_problemas(muestra):
    contenido, dia = muestra("precios_pibcic_20261223.1"), date(2026, 12, 23)
    lineas = contenido.splitlines(keepends=True)
    assert c.continuo(b"".join(lineas[:5] + lineas[6:]), dia).estado == "incompleta"
    assert c.continuo(b"".join(lineas[:5] + lineas[4:]), dia).estado == "duplicada"
    assert c.continuo(contenido, date(2026, 12, 22)).estado == "formato desconocido"
    assert c.continuo(contenido.replace("MínimoPT".encode(), b"Otra"), dia).estado == "formato desconocido"


def test_por_dias():
    dias = [HOY - timedelta(days=n) for n in (4, 3, 2, 1, 0)]
    celdas = c.por_dias([dias[0], dias[1], dias[1]], dias, HOY, retraso=1)
    assert [celdas[d].estado for d in dias] == ["disponible", "duplicada", "ausente", "no publicada", "no publicada"]


def test_ree_usa_el_dia_de_madrid():
    r = {"included": [{"type": "Demanda", "attributes": {"values": [
        {"value": 1.0, "datetime": "2025-10-01T00:00:00.000+02:00"},
        {"value": None, "datetime": "2025-10-02T00:00:00.000+02:00"}]}}]}
    assert c.ree(json.dumps(r), "Demanda") == [date(2025, 10, 1)]
    for mala in (json.dumps(r), "<html>", "{}"):
        with pytest.raises(ErrorDatos):
            c.ree(mala, "Eólica")


def test_tiempo():
    horas = [f"2024-03-0{d}T{h:02d}:00" for d in (6, 7, 8) for h in range(24)]
    lugar = {"hourly": {"time": horas, "viento": [None] * 42 + [1.0] * 30}}
    dias = [date(2024, 3, d) for d in (6, 7, 8)]
    celdas = c.tiempo(json.dumps([lugar, lugar]), ["a", "b"], ["viento"], dias)
    assert [celdas[d, "viento"].estado for d in dias] == ["ausente", "incompleta", "disponible"]
    with pytest.raises(ErrorDatos):
        c.tiempo('{"error": true}', ["a", "b"], ["viento"], dias)


def test_sin_descargas_todo_es_error_de_descarga(tmp_path):
    vacios = {n: Almacen(tmp_path, catalogo.FUENTES[n]) for n in ("omie", "gas", "tiempo")}
    celdas = principal.matriz(vacios, HOY)
    assert {x.estado for x in celdas.values()} == {"error de descarga"}


def test_tramos():
    assert principal.tramos([date(2024, 1, 3), date(2024, 1, 1), date(2024, 1, 2), date(2024, 1, 7)]) == "2024-01-01 a 2024-01-03, 2024-01-07"


def test_dias_sin_prevision_del_momento(tmp_path):
    almacenes = {n: Almacen(tmp_path, catalogo.FUENTES[n]) for n in ("omie", "gas", "tiempo", "pronostico")}
    a = almacenes["pronostico"]
    a.manifiesto = [{"clave": d, "estado": "aceptado", "descargado_utc": f"{d}T08:52:00Z"} for d in ("2026-12-20", "2026-12-22")]
    a.sin_fichero = {"2026-12-23": {"estado": "error", "detalle": "HTTP 429"}}
    celdas = principal.matriz(almacenes, HOY)
    assert [celdas["Open-Meteo", "Previsión del momento", date(2026, 12, d)].estado for d in range(20, 25)] == [
        "disponible", "ausente", "disponible", "error de descarga", "no publicada"]
