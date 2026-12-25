"""Qué se pide para el historial y cómo se reanuda."""
from datetime import date

import catalogo
import historial
from comprobar.muestra import tramos_tiempo
from comun.almacen import Almacen
from fuentes.descarga import Respuesta

HOY = date(2026, 12, 24)


def test_los_tramos_cubren_todo_sin_solaparse():
    tramos = historial.tramos_tiempo(HOY)
    cubiertos = [d for _, a, b in tramos for d in historial.dias(a, b)]
    assert cubiertos == historial.dias(date(2024, 3, 1), date(2026, 12, 23))
    assert all((b - a).days < 14 for _, a, b in tramos)


def test_los_tramos_coinciden_con_los_de_la_muestra():
    claves = {c for c, _, _ in historial.tramos_tiempo(HOY)}
    assert {f"{a}_{b}" for a, b in tramos_tiempo() if a >= historial.INICIO_TIEMPO} <= claves


def test_todas_las_subastas():
    claves = {c for c, _ in historial.tareas_omie(HOY)}
    assert "marginalpibc_2024061306" in claves and "marginalpibc_2024061404" not in claves
    assert len(claves) == 1089 * 2 + 165 * 6 + 924 * 3


def test_se_reanuda_pidiendo_solo_lo_que_falta(tmp_path, monkeypatch, muestra):
    pedidas = []
    monkeypatch.setattr(historial, "almacen", lambda f: Almacen(tmp_path, catalogo.FUENTES[f]))

    def tareas(_hoy):
        def bien():
            pedidas.append("bien")
            return "marginalpdbc_20251001.1", Respuesta("ok", muestra("marginalpdbc_20251001.1"))

        def mal():
            pedidas.append("mal")
            return "marginalpdbc_20251002.1", Respuesta("error", detalle="HTTP 500")
        return [("marginalpdbc_20251001", bien), ("marginalpdbc_20251002", mal)]
    monkeypatch.setitem(historial.TAREAS, "omie", tareas)
    assert historial.descargar("omie", HOY) == {"marginalpdbc_20251002": "HTTP 500"}
    assert historial.descargar("omie", HOY) == {"marginalpdbc_20251002": "HTTP 500"}
    assert sorted(pedidas) == ["bien", "mal", "mal"]
    assert Almacen(tmp_path, catalogo.FUENTES["omie"]).sin_fichero["marginalpdbc_20251002"]["detalle"] == "HTTP 500"


def test_deja_de_pedir_cuando_se_agota_el_limite(tmp_path, monkeypatch):
    pedidas = []
    monkeypatch.setattr(historial, "almacen", lambda f: Almacen(tmp_path, catalogo.FUENTES[f]))
    monkeypatch.setitem(historial.PAUSA, "tiempo", 0)

    def rechazada():
        pedidas.append(1)
        return "x.json", Respuesta("error", detalle="HTTP 429")
    monkeypatch.setitem(historial.TAREAS, "tiempo", lambda _hoy: [(str(n), rechazada) for n in range(20)])
    assert len(historial.descargar("tiempo", HOY)) == 20
    assert len(pedidas) == historial.MAX_LIMITE
