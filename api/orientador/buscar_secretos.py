"""Formas de secreto que no pueden quedar escritas en un documento del repositorio (Bloque 41)."""

import re

# Claves de Google: "AIza..." (clasicas) y "AQ...." (nuevas)
CLAVE_GOOGLE = re.compile(r"AIza[0-9A-Za-z_\-]{35}|AQ\.[0-9A-Za-z_\-]{30,}")
# NOMBRE_KEY=valor, POSTGRES_PASSWORD: valor, etc.
ASIGNACION = re.compile(r"\b[A-Z_]*(?:KEY|PASSWORD|TOKEN|SECRET)\s*[=:]\s*[^\s|`]+")


def con_forma_de_secreto(texto):
    return bool(CLAVE_GOOGLE.search(texto) or ASIGNACION.search(texto))
