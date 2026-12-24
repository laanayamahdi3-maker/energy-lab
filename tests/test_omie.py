"""Lectura de ficheros reales de OMIE guardados en tests/muestras/omie."""
import hashlib
from datetime import date, datetime, timezone

import pytest

from comun.esquema import ErrorDatos, a_csv, huecos
from normalizar import omie

DIARIO = "marginalpdbc_20251001.1"


@pytest.mark.parametrize("nombre, periodos, minutos", [
    ("marginalpdbc_20240331.1", 23, 60),   # cambio de hora de marzo
    ("marginalpdbc_20241027.1", 25, 60),   # cambio de hora de octubre
    ("marginalpdbc_20250930.1", 24, 60),   # último día por horas
    ("marginalpdbc_20251001.1", 96, 15),   # primer día por cuartos
    ("marginalpdbc_20251026.1", 100, 15),
    ("marginalpdbc_20260329.1", 92, 15),
    ("marginalpibc_2024011002.1", 28, 60),  # con las 4 últimas horas del día anterior
    ("marginalpibc_2024033104.1", 20, 60),
    ("marginalpibc_2025031701.1", 24, 60),
    ("marginalpibc_2025031801.1", 24, 60),
    ("marginalpibc_2025031901.1", 96, 15),
    ("marginalpibc_2026070103.1", 48, 15),  # solo la segunda mitad del día
])
def test_lee_las_muestras_reales(muestra, nombre, periodos, minutos):
    filas, repetidas = omie.leer(nombre, muestra(nombre))
    assert len(filas) == periodos * 2  # España y Portugal
    assert {f.duracion_min for f in filas} == {minutos}
    assert repetidas == 0
    assert huecos(filas) == []


def test_del_ultimo_dia_por_horas_al_primero_por_cuartos_no_hay_hueco(muestra):
    filas = [f for n in ("marginalpdbc_20250930.1", DIARIO) for f in omie.leer(n, muestra(n))[0]]
    assert huecos(filas) == []


def test_la_tercera_subasta_empieza_a_mediodia(muestra):
    nombre = "marginalpibc_2026070103.1"
    primera = omie.leer(nombre, muestra(nombre))[0][0]
    assert (primera.mercado, primera.sesion, primera.periodo_original) == ("intradiario", 3, 49)
    assert primera.inicio_utc == datetime(2026, 7, 1, 10, 0, tzinfo=timezone.utc)  # 12:00 en Madrid


def test_la_misma_hora_en_subastas_de_dos_dias_se_conserva(muestra):
    filas = [f for n in ("marginalpibc_2024011002.1", "marginalpibc_2024011102.1") for f in omie.leer(n, muestra(n))[0]]
    hora_21 = [f for f in filas if f.zona == "ES" and f.fecha_mercado == date(2024, 1, 10) and f.periodo_original == 21]
    assert {f.fecha_sesion: f.valor for f in hora_21} == {date(2024, 1, 10): 122.0, date(2024, 1, 11): 154.11}
    assert len({f.clave for f in filas}) == len(filas)
    assert huecos(filas) == []


def test_solo_la_segunda_subasta_puede_traer_el_dia_anterior(muestra):
    with pytest.raises(ErrorDatos):
        omie.leer("marginalpibc_2024011003.1", muestra("marginalpibc_2024011002.1"))


def test_fichero_publicado_vacio(muestra):
    with pytest.raises(omie.FicheroVacio):
        omie.leer("marginalpibc_2025100801.1", muestra("marginalpibc_2025100801.1"))


def test_cada_fila_apunta_a_su_fichero_original(muestra):
    contenido = muestra(DIARIO)
    filas, _ = omie.leer(DIARIO, contenido)
    assert {f.original_sha256 for f in filas} == {hashlib.sha256(contenido).hexdigest()}


def test_portugal_y_espana_no_se_cruzan():
    texto = b"MARGINALPDBC;\r\n2025;01;15;1;10.5;20.25;\r\n*\r\n"
    filas, _ = omie.leer("marginalpdbc_20250115.1", texto)
    assert {f.zona: f.valor for f in filas} == {"PT": 10.5, "ES": 20.25}


def test_leer_dos_veces_da_el_mismo_csv(muestra):
    assert a_csv(omie.leer(DIARIO, muestra(DIARIO))[0]) == a_csv(omie.leer(DIARIO, muestra(DIARIO))[0])


L = b"2025;01;15;1;10;20;\r\n"


@pytest.mark.parametrize("contenido", [
    b"",
    b"<html><body>Error</body></html>",
    b"MARGINALPDBC;\r\n*\r\n",                                # sin periodos
    b"MARGINALPDBC;\r\n" + L,                                  # cortado
    b"MARGINALPDBC;\r\n2025;01;15;1;10;\r\n*\r\n",            # falta una columna
    b"MARGINALPDBC;\r\n2025;01;15;1;10;20;30;\r\n*\r\n",      # sobra una columna
    b"MARGINALPDBC;\r\n2025;01;16;1;10;20;\r\n*\r\n",         # otro día
    b"MARGINALPDBC;\r\n2025;01;15;25;10;20;\r\n*\r\n",        # periodo que no existe
    b"MARGINALPDBC;\r\n2025;01;15;1;diez;20;\r\n*\r\n",
    b"MARGINALPDBC;\r\n" + L + b"2025;01;15;1;10;21;\r\n*\r\n",  # repetido con otro precio
])
def test_rechaza_ficheros_dudosos(contenido):
    with pytest.raises(ErrorDatos):
        omie.leer("marginalpdbc_20250115.1", contenido)


def test_linea_repetida_igual_se_descarta():
    filas, repetidas = omie.leer("marginalpdbc_20250115.1", b"MARGINALPDBC;\r\n" + L + L + b"*\r\n")
    assert (len(filas), repetidas) == (2, 2)


@pytest.mark.parametrize("nombre", ["otro.txt", "marginalpdbc_2025011501.1", "marginalpibc_20250115.1"])
def test_rechaza_nombres_desconocidos(nombre):
    with pytest.raises(ErrorDatos):
        omie.leer(nombre, b"MARGINALPDBC;\r\n" + L + b"*\r\n")
