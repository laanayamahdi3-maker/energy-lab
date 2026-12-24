"""El almacén: originales intactos, repetible, correcciones anotadas y ficheros malos rechazados."""
import csv
import hashlib
import json
import shutil
from dataclasses import replace

import pytest

import catalogo
from comun.almacen import Almacen
from comun.esquema import ErrorDatos

DIARIO = "marginalpdbc_20251001"


def foto(raiz):
    return {str(p.relative_to(raiz)): hashlib.sha256(p.read_bytes()).hexdigest() for p in raiz.rglob("*") if p.is_file()}


def leer(ruta):
    with ruta.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture
def omie(tmp_path):
    return lambda: Almacen(tmp_path, catalogo.FUENTES["omie"])


def meter(a, nombre, contenido, momento="2026-01-01T00:00:00Z"):
    resultado = a.guardar(nombre.split(".")[0], nombre, contenido, momento, "https://ejemplo")
    a.cerrar()
    return resultado, a.normalizar()


def test_guarda_el_original_intacto_y_anota_de_donde_salio(omie, muestra, tmp_path):
    contenido = muestra(DIARIO + ".1")
    assert meter(omie(), DIARIO + ".1", contenido) == ("nuevo", (1, 0))
    assert (tmp_path / "originales/omie" / (DIARIO + ".1")).read_bytes() == contenido
    entrada, = leer(tmp_path / "manifiesto/omie.csv")
    assert (entrada["sha256"], entrada["datos"], entrada["estado"]) == (hashlib.sha256(contenido).hexdigest(), "192", "aceptado")


def test_repetir_no_cambia_nada_aunque_la_hora_sea_otra(omie, muestra, tmp_path):
    meter(omie(), DIARIO + ".1", muestra(DIARIO + ".1"))
    antes = foto(tmp_path)
    assert meter(omie(), DIARIO + ".1", muestra(DIARIO + ".1"), "2026-02-02T00:00:00Z") == ("igual", (0, 0))
    assert foto(tmp_path) == antes


def test_se_puede_rehacer_todo_desde_los_originales(omie, muestra, tmp_path):
    for nombre in ("marginalpibc_2024011002.1", "marginalpibc_2024011102.1", "precios_pibcic_20261223.1", DIARIO + ".1"):
        meter(omie(), nombre, muestra(nombre))
    antes = foto(tmp_path)
    for p in (tmp_path / "normalizados").rglob("*.csv"):
        p.unlink()
    omie().normalizar()
    assert foto(tmp_path) == antes


def test_una_correccion_conserva_los_dos_originales_y_anota_el_cambio(omie, muestra, tmp_path):
    original = muestra(DIARIO + ".1")
    corregido = original.replace(b"2025;10;01;1;105.1;105.1;", b"2025;10;01;1;105.1;99.9;")
    assert corregido != original
    meter(omie(), DIARIO + ".1", original)
    assert meter(omie(), DIARIO + ".2", corregido, "2026-03-03T00:00:00Z") == ("cambiado", (1, 1))
    assert (tmp_path / "originales/omie" / (DIARIO + ".1")).read_bytes() == original
    cambio, = leer(tmp_path / "cambios/omie.csv")
    assert (cambio["valor_anterior"], cambio["valor_nuevo"], cambio["detectado_utc"]) == ("105.1", "99.9", "2026-03-03T00:00:00Z")
    assert cambio["sha256_anterior"] != cambio["sha256_nuevo"]
    antes = foto(tmp_path)
    assert meter(omie(), DIARIO + ".2", corregido) == ("igual", (0, 0))
    assert foto(tmp_path) == antes


def test_un_cambio_sin_cambiar_el_nombre_no_pisa_el_original(omie, muestra, tmp_path):
    original = muestra(DIARIO + ".1")
    meter(omie(), DIARIO + ".1", original)
    assert meter(omie(), DIARIO + ".1", original.replace(b";1;105.1;105.1;", b";1;105.1;1.5;"))[0] == "cambiado"
    assert (tmp_path / "originales/omie" / (DIARIO + ".1")).read_bytes() == original
    assert len(list((tmp_path / "originales/omie").iterdir())) == 2
    # Si la fuente vuelve al valor de antes, manda lo último
    assert meter(omie(), DIARIO + ".1", original) == ("cambiado", (1, 1))
    assert len(leer(tmp_path / "cambios/omie.csv")) == 2


@pytest.mark.parametrize("nombre, cambiar, motivo", [
    (DIARIO + ".2", lambda c: b"<html>Error</html>", "página de error"),
    (DIARIO + ".2", lambda c: b"".join(c.splitlines(keepends=True)[:50]) + b"*\r\n", "ya había 192"),
    (DIARIO + ".2", lambda c: b"MARGINALPDBC;\r\n*\r\n", "ya había 192"),
    (DIARIO + ".0", lambda c: c.replace(b";1;105.1;105.1;", b";1;105.1;1.5;"), "versión anterior"),
])
def test_un_fichero_peor_no_sustituye_al_bueno(omie, muestra, tmp_path, nombre, cambiar, motivo):
    meter(omie(), DIARIO + ".1", muestra(DIARIO + ".1"))
    antes = foto(tmp_path / "normalizados")
    malo = cambiar(muestra(DIARIO + ".1"))
    assert meter(omie(), nombre, malo) == ("rechazado", (0, 0))
    assert meter(omie(), nombre, malo) == ("rechazado", (0, 0))  # se anota una sola vez
    assert foto(tmp_path / "normalizados") == antes
    anotado, = [e for e in leer(tmp_path / "manifiesto/omie.csv") if e["estado"] == "rechazado"]
    assert motivo in anotado["motivo"]


def test_un_rechazo_se_vuelve_a_evaluar_si_el_lector_mejora(muestra, tmp_path):
    def falla(*_):
        raise ErrorDatos("todavía no lo entiendo")
    a = Almacen(tmp_path, replace(catalogo.FUENTES["omie"], leer=falla))
    assert a.guardar("x", DIARIO + ".1", muestra(DIARIO + ".1"), "2026", "u") == "rechazado"
    a.cerrar()
    assert meter(Almacen(tmp_path, catalogo.FUENTES["omie"]), DIARIO + ".1", muestra(DIARIO + ".1"))[0] == "nuevo"


def test_una_subasta_vacia_queda_anotada_sin_datos(omie, muestra, tmp_path):
    assert meter(omie(), "marginalpibc_2025100801.1", muestra("marginalpibc_2025100801.1")) == ("nuevo", (0, 0))
    entrada, = leer(tmp_path / "manifiesto/omie.csv")
    assert (entrada["estado"], entrada["datos"]) == ("vacío", "0")


def test_detecta_un_original_modificado_a_mano(omie, muestra, tmp_path):
    meter(omie(), DIARIO + ".1", muestra(DIARIO + ".1"))
    ruta = tmp_path / "originales/omie" / (DIARIO + ".1")
    ruta.write_bytes(ruta.read_bytes().replace(b"105.1", b"105.2"))
    with pytest.raises(ErrorDatos, match="modificado"):
        omie().normalizar()


def test_ree_ignora_la_cache_pero_no_los_valores(tmp_path):
    def respuesta(valor, caduca):
        return json.dumps({"data": {"meta": caduca}, "included": [{"type": "Demanda", "attributes": {"values": [
            {"value": valor, "datetime": "2025-10-01T00:00:00.000+02:00"}]}}]}).encode()
    a = Almacen(tmp_path, catalogo.FUENTES["ree"])
    assert [a.guardar("d", "d.json", respuesta(v, c), "2026", "u") for v, c in ((1, "a"), (1, "b"), (2, "b"))] == ["nuevo", "igual", "cambiado"]


def test_red_electrica_se_guarda_en_una_carpeta_que_no_se_publica():
    assert catalogo.RAICES["ree"].parts[0] == "privado"
    assert "privado/" in (catalogo.PUBLICO.resolve().parent / ".gitignore").read_text().split()


def test_los_datos_publicados_salen_de_sus_originales(tmp_path):
    """Rehace desde los originales lo que hay en datos/ y comprueba que sale lo mismo."""
    publicas = [n for n, raiz in catalogo.RAICES.items() if raiz == catalogo.PUBLICO]
    for carpeta in ("originales", "manifiesto"):
        shutil.copytree(catalogo.PUBLICO / carpeta, tmp_path / carpeta)
    for nombre in publicas:
        a = Almacen(tmp_path, catalogo.FUENTES[nombre])
        a.normalizar()
        assert all(a.contenido(e) for e in a.manifiesto if e["estado"] == "respaldo")
    assert foto(tmp_path / "normalizados") == foto(catalogo.PUBLICO / "normalizados")
