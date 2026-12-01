"""Envia los casos por HTTP al servidor en marcha."""

import sys

import httpx2

from casos import CASOS, ejecutar_caso

BASE_URL = "http://127.0.0.1:8000"


def main(base_url):
    cumplidos = 0
    for caso in CASOS:
        # Una conexion por caso: tras un 500 el servidor la cierra. El modelo puede tardar
        with httpx2.Client(base_url=base_url, timeout=60) as cliente:
            ok, estado, cuerpo = ejecutar_caso(cliente, caso)
        print(f"{'PASA ' if ok else 'FALLA'} {caso['id']} {caso['metodo']} {caso['ruta']} "
              f"-> esperado {caso['estado']}, obtenido {estado}")
        if not ok:
            print(f"  Se esperaba {caso['contiene']!r}. Respuesta: {cuerpo[:180]}")
        cumplidos += int(ok)
    print(f"\n{cumplidos} de {len(CASOS)} casos cumplidos")
    return 0 if cumplidos == len(CASOS) else 1


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else BASE_URL
    try:
        resultado = main(base)
    except httpx2.RequestError as exc:
        sys.exit(f"No se pudo conectar a {base} ({type(exc).__name__}). Arranca el servicio.")
    sys.exit(resultado)
