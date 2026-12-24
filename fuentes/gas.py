"""Descarga el Excel anual de MIBGAS."""

from fuentes.descarga import pedir


def descargar(anio):
    return pedir(f"https://www.mibgas.es/es/file-access/MIBGAS_Data_{anio}.xlsx", {"path": f"AGNO_{anio}/XLS"})
