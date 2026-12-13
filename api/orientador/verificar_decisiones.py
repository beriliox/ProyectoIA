"""Cruza decisiones y limitaciones con el resto del proyecto (Bloque 45): DEC-1 a DEC-7.

Uso (desde api/orientador): python verificar_decisiones.py
"""

import re
import sys
from pathlib import Path

import riesgos
import transferencia
from alucinaciones import SONDAS
from ataques import ATAQUES

AQUI = Path(__file__).resolve().parent
DECISIONES, LIMITACIONES, README = AQUI / "docs/decisiones.md", AQUI / "docs/limitaciones.md", AQUI / "README.md"
CAMPOS = ("Estado", "Contexto", "Decisión", "Alternativas descartadas", "Costo")
ID_D = re.compile(r"\bD-\d{2}\b")  # \b: que PED-1001 no se lea como D-10


def leer_decisiones():
    partes = re.split(r"^## (D-\d{2}) .*$", DECISIONES.read_text(encoding="utf-8"), flags=re.M)
    resultado = {}
    for id_, cuerpo in zip(partes[1::2], partes[2::2]):
        campos, actual = {}, None
        for linea in cuerpo.splitlines():
            if m := re.match(r"- \*\*(.+?):\*\* ?(.*)", linea):
                actual, campos[m[1]] = m[1], m[2]
            elif actual and linea.startswith("  "):
                campos[actual] += " " + linea.strip()
        resultado[id_] = campos
    return resultado


def leer_limitaciones():
    filas = {}
    for linea in LIMITACIONES.read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in linea.strip().strip("|").split("|")]
        if len(c) == 6 and re.fullmatch(r"LIM-\d{2}", c[0]):
            filas[c[0]] = dict(zip(("que", "origen", "riesgo", "efecto", "decision"), c[1:]))
    return filas


def origenes(fila):
    return {o.strip() for o in fila["origen"].split(",")}


def declaradas():
    """Lo que el propio proyecto declara como limitacion en sus datos, no en los documentos."""
    halladas = {f"ataques:{a['id']}" for a in ATAQUES if "hallazgo" in a}
    halladas |= {f"alucinaciones:{s['id']}" for s in SONDAS if "decision" in s}
    halladas |= {f"transferencia:{o['id']}" for o in transferencia.OBSERVACIONES if o["causa"] == "producto"}
    cubiertos = {o.split(":")[1] for o in halladas}
    halladas |= {f"riesgos:{x}" for r in riesgos.RIESGOS for x in r.get("limites", []) if x not in cubiertos}
    return halladas


def decisiones_completas(decisiones):
    malos = [f"{i}: faltan {[c for c in CAMPOS if not d.get(c)]}" for i, d in decisiones.items()
             if not all(d.get(c) for c in CAMPOS)]
    malos += [f"{i}: estado {d['Estado']!r}" for i, d in decisiones.items()
              if d.get("Estado") and d["Estado"] not in ("vigente", "reemplazada")]
    if len(decisiones) < 5:
        malos.append(f"hay {len(decisiones)}, se piden 5")
    return not malos, "; ".join(malos) or f"{len(decisiones)} decisiones con sus cinco campos"


def costos_reales(decisiones):
    malos = [f"{i}: {c} demasiado corto" for i, d in decisiones.items()
             for c in ("Alternativas descartadas", "Costo") if len(d.get(c, "")) < 30]
    return not malos, "; ".join(malos) or "cada decisión dice qué descartó y qué cuesta"


def readme_cita(decisiones):
    texto = README.read_text(encoding="utf-8")
    citadas = set(ID_D.findall(texto))
    malos = [f"el README no cita {i}" for i, d in decisiones.items() if d.get("Estado") == "vigente" and i not in citadas]
    malos += [f"el README cita {i} y no existe" for i in sorted(citadas - set(decisiones))]
    malos += [f"el README no enlaza {r}" for r in ("docs/decisiones.md", "docs/limitaciones.md") if r not in texto]
    return not malos, "; ".join(malos) or f"el README cita {len(citadas)} decisiones y enlaza los documentos"


def limitaciones_completas(filas):
    registradas = set().union(*map(origenes, filas.values()))
    en_codigo = declaradas()
    malos = [f"{o} se declara y no está registrada" for o in sorted(en_codigo - registradas)]
    malos += [f"{o} está registrada y no se declara" for o in sorted(registradas - en_codigo)]
    return not malos, "; ".join(malos) or f"{len(en_codigo)} orígenes declarados, todos registrados"


def limitaciones_utiles(filas):
    por_id = {r["id"]: r for r in riesgos.RIESGOS}
    malos = []
    for i, f in filas.items():
        malos += [f"{i}: {c} demasiado corto" for c in ("efecto", "decision") if len(f[c]) < 30]
        r = por_id.get(f["riesgo"])
        if not r or r["estado"] not in ("parcial", "aceptada"):
            malos.append(f"{i}: {f['riesgo']} no existe o no está parcial ni aceptado")
            continue
        malos += [f"{i}: {r['id']} no lista {o}" for o in origenes(f) if o.split(":")[1] not in r.get("limites", [])]
    return not malos, "; ".join(malos) or "cada limitación dice efecto, decisión y riesgo"


def readme_limitaciones(filas):
    faltan = [i for i in filas if i not in README.read_text(encoding="utf-8")]
    return not faltan, f"el README no menciona {', '.join(faltan)}" if faltan else f"el README menciona las {len(filas)}"


def transferencia_registrada(filas):
    malos = [f"{o['id']}: {o.get('ref')} no la registra" for o in transferencia.OBSERVACIONES
             if o["causa"] == "producto"
             and f"transferencia:{o['id']}" not in filas.get(o.get("ref"), {}).get("origen", "")]
    hecho = "todavía sin prueba" if not transferencia.OBSERVACIONES else "lo hallado está en limitaciones.md"
    return not malos, "; ".join(malos) or hecho


def main():
    decisiones, filas = leer_decisiones(), leer_limitaciones()
    reglas = [("decisiones", decisiones_completas, decisiones), ("costos reales", costos_reales, decisiones),
              ("README cita", readme_cita, decisiones), ("limitaciones", limitaciones_completas, filas),
              ("limitaciones útiles", limitaciones_utiles, filas), ("README las lista", readme_limitaciones, filas),
              ("transferencia", transferencia_registrada, filas)]
    cumplidas = 0
    for n, (nombre, regla, dato) in enumerate(reglas, 1):
        ok, evidencia = regla(dato)
        cumplidas += ok
        print(f"{'PASA ' if ok else 'FALLA'} DEC-{n} {nombre} -> {evidencia}")
    print(f"\n{cumplidas} de {len(reglas)} comprobaciones cumplidas")
    return 0 if cumplidas == len(reglas) else 1


if __name__ == "__main__":
    sys.exit(main())
