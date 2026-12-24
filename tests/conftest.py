"""Preparación común. Los tests nunca se conectan a internet: si uno lo intenta, falla."""
import socket
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))


@pytest.fixture(autouse=True)
def sin_internet(monkeypatch):
    def bloqueado(*_a, **_k):
        raise RuntimeError("los tests no pueden conectarse a internet")
    monkeypatch.setattr(socket.socket, "connect", bloqueado)
    monkeypatch.setattr(socket.socket, "connect_ex", bloqueado)
    monkeypatch.setattr(socket, "getaddrinfo", bloqueado)


@pytest.fixture
def muestra():
    return lambda nombre: (RAIZ / "tests" / "muestras" / "omie" / nombre).read_bytes()
