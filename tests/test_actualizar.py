"""La actualización diaria: qué se vuelve a mirar, cómo entra una corrección y qué pasa si algo falla."""
import csv
import json
from datetime import date, datetime, timedelta, timezone

import pytest

import actualizar
import catalogo
import cobertura
import historial
from comun.almacen import Almacen
from comun.esquema import ErrorDatos
from fuentes import tiempo as f_tiempo
from fuentes.descarga import LIMITE_DIARIO, Respuesta
from normalizar import tiempo

HOY = date(2026, 12, 25)
UTC = timezone.utc
CLAVE = "marginalpdbc_20251001"


@pytest.fixture
def datos(tmp_path, monkeypatch):
    """Un almacén vacío y ninguna espera."""
    for modulo in (actualizar, historial):
        monkeypatch.setattr(modulo, "almacen", lambda f: Almacen(tmp_path, catalogo.FUENTES[f]))
    monkeypatch.setattr(cobertura, "crear", lambda: "")
    monkeypatch.setattr(actualizar, "FUENTES", ("omie",))
    monkeypatch.setattr(actualizar, "ESPERA", 0)
    return tmp_path


def omie_da(monkeypatch, *respuestas):
    """OMIE contesta una cosa cada vez; la última se repite."""
    cola = list(respuestas)
    monkeypatch.setitem(historial.TAREAS, "omie", lambda _hoy: [(CLAVE, lambda: cola.pop(0) if len(cola) > 1 else cola[0])])


@pytest.mark.parametrize("fuente, clave, hoy, si", [
    ("omie", "marginalpdbc_20261215", HOY, True), ("omie", "marginalpibc_2026121403", HOY, False),
    ("omie", "marginalpibc_2026121501", HOY, True),
    ("gas", "2026", HOY, True), ("gas", "2025", HOY, False), ("gas", "2026", date(2027, 1, 20), True),
    ("gas", "2026", date(2027, 2, 10), False),
    ("tiempo", "2026-12-15_2026-12-28", HOY, True), ("tiempo", "2026-12-01_2026-12-14", HOY, False),
    ("tiempo", "2026-12-01_2026-12-14", date(2026, 12, 18), True),
])
def test_que_se_vuelve_a_consultar(fuente, clave, hoy, si):
    assert actualizar.reciente(fuente, hoy)(clave) is si


def test_la_revision_completa_no_reescribe_previsiones():
    assert actualizar.reciente("omie", HOY, True)("marginalpdbc_20240101")
    assert actualizar.reciente("gas", HOY, True)("2024")
    assert not actualizar.reciente("tiempo", HOY, True)("2024-03-01_2024-03-14")


def test_una_correccion_conserva_lo_anterior_y_queda_anotada(datos, monkeypatch, muestra):
    original = muestra(f"{CLAVE}.1")
    lineas = original.decode("latin-1").split("\r\n") if b"\r\n" in original else original.decode("latin-1").split("\n")
    campos = lineas[1].split(";")
    campos[4] = campos[5] = "999.99"
    corregido = original.replace(lineas[1].encode("latin-1"), ";".join(campos).encode("latin-1"))
    omie_da(monkeypatch, (f"{CLAVE}.1", Respuesta("ok", original)))
    assert actualizar.actualizar(HOY, True) == [("omie", 1, 0, [])]
    assert actualizar.actualizar(HOY, True) == [("omie", 0, 0, [])]  # repetir no cambia nada

    omie_da(monkeypatch, (f"{CLAVE}.2", Respuesta("ok", corregido)))
    (_, nuevos, cambios, problemas), = actualizar.actualizar(HOY, True)
    assert (nuevos, problemas) == (1, []) and cambios > 0
    assert {f.name for f in datos.rglob(f"{CLAVE}.*")} == {f"{CLAVE}.1", f"{CLAVE}.2"}
    with (datos / "cambios/omie.csv").open(encoding="utf-8") as f:
        anotados = list(csv.DictReader(f))
    assert len(anotados) == cambios and {c["valor_nuevo"] for c in anotados} == {"999.99"}


def test_si_falla_se_reintenta(datos, monkeypatch, muestra):
    omie_da(monkeypatch, ("", Respuesta("error", detalle="HTTP 429")), (f"{CLAVE}.1", Respuesta("ok", muestra(f"{CLAVE}.1"))))
    assert actualizar.actualizar(HOY) == [("omie", 1, 0, [])]


def test_no_insiste_si_el_limite_es_diario(datos, monkeypatch):
    consultas = []
    monkeypatch.setitem(historial.TAREAS, "omie", lambda _hoy: [(CLAVE, lambda: (consultas.append(1) or "", Respuesta("error", detalle=LIMITE_DIARIO)))])
    assert actualizar.actualizar(HOY) == [("omie", 0, 0, [f"no se pudo descargar {CLAVE} ({LIMITE_DIARIO})"])]
    assert len(consultas) == 1


def test_un_fallo_no_estropea_lo_guardado(datos, monkeypatch, muestra):
    omie_da(monkeypatch, (f"{CLAVE}.1", Respuesta("ok", muestra(f"{CLAVE}.1"))))
    actualizar.actualizar(HOY)
    omie_da(monkeypatch, ("", Respuesta("error", detalle="HTTP 500")))
    assert actualizar.actualizar(HOY, True) == [("omie", 0, 0, [f"no se pudo descargar {CLAVE} (HTTP 500)"])]
    a = Almacen(datos, catalogo.FUENTES["omie"])
    assert CLAVE in a.vigentes() and not a.sin_fichero


def test_un_fichero_raro_avisa_una_sola_vez(datos, monkeypatch, muestra):
    omie_da(monkeypatch, (f"{CLAVE}.1", Respuesta("ok", muestra(f"{CLAVE}.1"))))
    actualizar.actualizar(HOY)
    omie_da(monkeypatch, (f"{CLAVE}.2", Respuesta("ok", b"<html>mantenimiento</html>")))
    (*_, problemas), = actualizar.actualizar(HOY, True)
    assert len(problemas) == 1 and "rechazado" in problemas[0]
    assert actualizar.actualizar(HOY, True) == [("omie", 0, 0, [])]
    assert Almacen(datos, catalogo.FUENTES["omie"]).vigentes()[CLAVE]["nombre"] == f"{CLAVE}.1"


def test_un_excel_roto_es_un_error_y_no_detiene_el_proceso(datos, monkeypatch):
    monkeypatch.setitem(historial.TAREAS, "gas", lambda _hoy: [("2026", lambda: ("2026.xlsx", Respuesta("ok", b"<html>")))])
    assert list(historial.descargar("gas", HOY)) == ["2026"]


def test_el_codigo_de_salida_avisa(monkeypatch, tmp_path):
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "resumen.md"))
    monkeypatch.setattr(actualizar, "actualizar", lambda *_: [("omie", 3, 0, [])])
    assert actualizar.main([]) == 0
    monkeypatch.setattr(actualizar, "actualizar", lambda *_: [("omie", 3, 0, ["no se pudo descargar x"])])
    assert actualizar.main([]) == 1
    assert "no se pudo descargar x" in (tmp_path / "resumen.md").read_text(encoding="utf-8")


# --- Previsión del momento --------------------------------------------------

EMISION = datetime(2026, 12, 25, 0, tzinfo=UTC)
DESCARGA = datetime(2026, 12, 25, 8, 52, 10, tzinfo=UTC)


def prevision():
    horas = [f"{EMISION + timedelta(hours=h):%Y-%m-%dT%H:%M}" for h in range(96)]
    lugar = {"utc_offset_seconds": 0, "hourly_units": {"wind_speed_100m": "km/h", "shortwave_radiation": "W/m²"},
             "hourly": {"time": horas, "wind_speed_100m": [10.0] * 96, "shortwave_radiation": [5.0] * 96}}
    return json.dumps([lugar] * len(f_tiempo.PUNTOS)).encode()


def open_meteo(*emisiones):
    """Un Open-Meteo de mentira: da esas emisiones, una por consulta."""
    cola = [json.dumps({"last_run_initialisation_time": int(e.timestamp())}).encode() for e in emisiones]
    return lambda url, params=None: Respuesta("ok", cola.pop(0) if url == f_tiempo.URL_EMISION else prevision())


def test_prevision_del_momento(datos):
    def descargar(conocidas):
        return f_tiempo.descargar_ahora(conocidas, open_meteo(EMISION, EMISION), lambda: DESCARGA)
    assert actualizar.capturar_pronostico(HOY, descargar) == {}
    a = Almacen(datos, catalogo.FUENTES["pronostico"])
    assert list(a.vigentes()) == ["2026-12-25T00Z"]
    assert a.normalizar()[0] == 1
    huellas = {f.name: f.read_bytes() for f in datos.rglob("*") if f.is_file()}
    assert actualizar.capturar_pronostico(HOY, descargar) == {}  # la misma emisión no se guarda dos veces
    assert {f.name: f.read_bytes() for f in datos.rglob("*") if f.is_file()} == huellas


def test_no_se_guarda_si_la_emision_cambia_a_medias(datos):
    def descargar(conocidas):
        return f_tiempo.descargar_ahora(conocidas, open_meteo(EMISION, EMISION + timedelta(hours=6)), lambda: DESCARGA)
    assert actualizar.capturar_pronostico(HOY, descargar) == {str(HOY): "salió otra emisión durante la descarga"}
    a = Almacen(datos, catalogo.FUENTES["pronostico"])
    assert not a.vigentes() and "otra emisión" in a.sin_fichero[str(HOY)]["detalle"]


def test_solo_son_prevision_las_horas_que_no_han_pasado():
    nombre = "20261225T0000Z_descarga_20261225T085210Z.json"
    filas, _ = tiempo.leer_ahora(nombre, prevision())
    assert {f.emision_tipo for f in filas} == {"real"} and {f.emision_utc for f in filas} == {EMISION}
    assert {f.disponible_utc for f in filas} == {datetime(2026, 12, 25, 8, 53, tzinfo=UTC)}
    viento = [f for f in filas if f.variable == "viento_100m" and f.punto == "Galicia"]
    assert (viento[0].valido_utc.hour, viento[-1].valido_utc) == (9, datetime(2026, 12, 26, 23, tzinfo=UTC))
    sol = [f for f in filas if f.variable == "radiacion_solar" and f.punto == "Galicia"]
    assert sol[0].valido_utc.hour == 10  # la media de 8 a 9 ya había empezado


@pytest.mark.parametrize("hora, apto", [("105900", "sí"), ("110001", "no")])
def test_apta_solo_si_se_descargo_antes_del_cierre(hora, apto):
    """En invierno el mercado cierra a las 11:00 UTC."""
    filas, _ = tiempo.leer_ahora(f"20261225T0000Z_descarga_20261225T{hora}Z.json", prevision())
    manana = [f for f in filas if f.variable == "viento_100m" and f.valido_utc == datetime(2026, 12, 26, 12, tzinfo=UTC)]
    assert {f.apto_backtesting for f in manana} == {apto}


def test_nombre_de_prevision_no_reconocido():
    with pytest.raises(ErrorDatos):
        tiempo.leer_ahora("prevision.json", prevision())
