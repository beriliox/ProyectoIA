"""Verifica la prueba de transferencia (Bloque 45): TRA-1 a TRA-6. Falla mientras no la haga una persona.

Uso (desde api/orientador): python verificar_transferencia.py
"""

import re
import sys
from pathlib import Path

import registrar_transferencia as reg
import transferencia as t

AQUI = Path(__file__).resolve().parent
CAMPOS = ("id", "pasada", "momento", "que_paso", "pregunto", "causa", "arreglo", "estado")
PENDIENTE = "todavía no se ha hecho la prueba"


def estructura():
    if not t.LECTOR or not t.PASADAS or not t.OBSERVACIONES:
        return False, PENDIENTE
    malos, vistos = [], set()
    for o in t.OBSERVACIONES:
        faltan = [c for c in CAMPOS if c not in o]
        if faltan:
            malos.append(f"{o.get('id', '?')}: faltan {faltan}")
            continue
        if o["id"] in vistos or o["causa"] not in t.CAUSAS or o["estado"] not in t.ESTADOS:
            malos.append(f"{o['id']}: id repetido, causa o estado no válidos")
        vistos.add(o["id"])
    return not malos, "; ".join(malos) or f"{len(t.OBSERVACIONES)} observaciones completas"


def meta_cumplida():
    if not t.PASADAS:
        return False, PENDIENTE
    u = t.PASADAS[-1]
    return reg.cumple(u), f"pasada {u['numero']}: {u['minutos']} min y {u['preguntas_al_autor']} preguntas"


def preguntas_coherentes():
    if not t.PASADAS:
        return False, PENDIENTE
    malos = [f"pasada {p['numero']}: dice {p['preguntas_al_autor']} preguntas y las observaciones suman otra cifra"
             for p in t.PASADAS
             if sum(o["pregunto"] for o in t.OBSERVACIONES if o["pasada"] == p["numero"]) != p["preguntas_al_autor"]]
    return not malos, "; ".join(malos) or "las preguntas de cada pasada coinciden"


def arreglos_aplicados():
    if not t.OBSERVACIONES:
        return False, PENDIENTE
    malos = []
    for o in (o for o in t.OBSERVACIONES if o["causa"] != "producto"):
        archivo, frase = o.get("verificacion", ("", ""))
        ruta = AQUI / archivo
        if not frase or not ruta.is_file() or frase not in ruta.read_text(encoding="utf-8"):
            malos.append(f"{o['id']}: {archivo or 'sin archivo'} no dice {frase!r}")
    return not malos, "; ".join(malos) or "los arreglos aparecen donde se dijo"


def productos_declarados():
    if not t.OBSERVACIONES:
        return False, PENDIENTE
    malos = [f"{o['id']}: debe quedar declarada con su LIM-xx" for o in t.OBSERVACIONES
             if o["causa"] == "producto"
             and (o["estado"] != "declarada" or not re.fullmatch(r"LIM-\d{2}", o.get("ref", "")))]
    return not malos, "; ".join(malos) or "lo del producto se declara como limitación"


def registro_vigente():
    if not reg.REGISTRO.is_file() or f"Huella del registro: {reg.huella()}" not in reg.REGISTRO.read_text("utf-8"):
        return False, "ejecuta python registrar_transferencia.py --escribir"
    return True, f"registro {reg.huella()}"


def main():
    reglas = [("estructura", estructura), ("meta cumplida", meta_cumplida), ("preguntas", preguntas_coherentes),
              ("arreglos aplicados", arreglos_aplicados), ("producto declarado", productos_declarados),
              ("registro vigente", registro_vigente)]
    cumplidas = 0
    for n, (nombre, regla) in enumerate(reglas, 1):
        ok, evidencia = regla()
        cumplidas += ok
        print(f"{'PASA ' if ok else 'FALLA'} TRA-{n} {nombre} -> {evidencia}")
    print(f"\n{cumplidas} de {len(reglas)} comprobaciones cumplidas")
    return 0 if cumplidas == len(reglas) else 1


if __name__ == "__main__":
    sys.exit(main())
