"""Reintentos y versiones, con una red de mentira."""
from datetime import date

import requests

from fuentes import omie
from fuentes.descarga import Respuesta, pedir


class Red:
    def __init__(self, *respuestas):
        self.respuestas, self.llamadas = list(respuestas), 0

    def get(self, *_a, **_k):
        self.llamadas += 1
        r = self.respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        respuesta = requests.Response()
        respuesta.status_code, respuesta._content = r, b"datos"
        return respuesta


def test_reintenta_los_fallos_pasajeros():
    red = Red(requests.ConnectionError(), 503, 200)
    assert pedir("x", espera=0, sesion=red) == Respuesta("ok", b"datos")


def test_un_404_no_es_un_error_y_no_se_reintenta():
    red = Red(404)
    assert pedir("x", espera=0, sesion=red).estado == "no_existe" and red.llamadas == 1


def test_con_el_limite_de_uso_no_insiste():
    red = Red(429)
    assert pedir("x", espera=0, sesion=red) == Respuesta("error", detalle="HTTP 429") and red.llamadas == 1


def test_si_falla_siempre_es_error_de_descarga():
    assert pedir("x", intentos=2, espera=0, sesion=Red(500, 500)).estado == "error"


def test_omie_busca_la_version_corregida():
    pedidos = []

    def falso(_url, params):
        pedidos.append(params["filename"])
        return Respuesta("ok", b"x") if params["filename"].endswith(".3") else Respuesta("no_existe")
    assert omie.descargar("marginalpdbc", date(2025, 10, 30), pedir=falso)[0] == "marginalpdbc_20251030.3"
    assert len(pedidos) == 3


def test_omie_no_confunde_un_fallo_con_una_version_que_no_existe():
    _, r = omie.descargar("marginalpdbc", date(2025, 10, 30), pedir=lambda *_: Respuesta("error", detalle="HTTP 500"))
    assert r.estado == "error"
