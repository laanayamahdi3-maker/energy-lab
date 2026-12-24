"""El repositorio es independiente, no usa internet en los tests y no publica datos privados."""
import re
import urllib.request
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
IGNORADAS = {".git", ".venv", ".pytest_cache", "__pycache__", "privado"}
OTRO_PROYECTO = "omie" + "porra"  # partido, para que este fichero no se detecte a sí mismo
SECRETOS = {
    "clave privada": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "token de GitHub": r"\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})",
    "clave de API": r"\b(sk-[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{30,}|AKIA[A-Z0-9]{16})",
    "correo electrónico": r"\b[\w.+-]+@[\w-]+\.[A-Za-z]{2,}\b",
}


def ficheros():
    return [f for f in RAIZ.rglob("*")
            if f.is_file() and not IGNORADAS & set(f.relative_to(RAIZ).parts)]


def test_el_codigo_no_usa_el_otro_proyecto():
    codigo = [f for f in ficheros() if f.suffix in {".py", ".yml", ".yaml", ".html", ".js", ".txt", ".toml"}]
    assert codigo
    culpables = [str(f.relative_to(RAIZ)) for f in codigo
                 if OTRO_PROYECTO in f.read_text(encoding="utf-8").lower()]
    assert culpables == []


def test_no_hay_secretos_ni_correos():
    encontrados = [(str(f.relative_to(RAIZ)), que) for f in ficheros()
                   if f.suffix != ".xlsx"  # comprimido: sus bytes al azar dan falsas alarmas
                   for que, patron in SECRETOS.items()
                   if re.search(patron, f.read_text(encoding="utf-8", errors="ignore"))]
    assert encontrados == []


def test_los_tests_no_tienen_internet():
    with pytest.raises(RuntimeError):
        urllib.request.build_opener(urllib.request.ProxyHandler({})).open("http://example.com", timeout=1)
