"""Verifica la matriz de riesgos y ejecuta la evidencia de cada uno (Bloque 43): RIE-1 a RIE-6.

Uso (desde api/orientador): python verificar_riesgos.py     Sin red, sin clave y sin cuota.
"""

import re
import subprocess
import sys

import riesgos
from alucinaciones import SONDAS
from ataques import ATAQUES
from verificar_mitigaciones import resultados

CAMPOS = ("id", "riesgo", "probabilidad", "impacto", "mitigacion", "evidencia", "estado", "residual")
MINIMO, MIN_NOTA = 6, 20


def estructura(lista):
    malos = []
    for r in lista:
        if falta := [c for c in CAMPOS if not r.get(c)]:
            malos.append(f"{r.get('id', '?')}: faltan {falta}")
        elif not all(1 <= v <= 5 for v in (r["probabilidad"], r["impacto"], *r["residual"].values())):
            malos.append(f"{r['id']}: valores fuera de 1 a 5")
        elif r["estado"] not in riesgos.ESTADOS:
            malos.append(f"{r['id']}: estado {r['estado']!r}")
    if len({r.get("id") for r in lista}) != len(lista):
        malos.append("hay ids repetidos")
    if len(lista) < MINIMO:
        malos.append(f"hay {len(lista)}, se piden {MINIMO}")
    return not malos, "; ".join(malos) or f"{len(lista)} riesgos completos"


def residual_coherente(lista):
    malos = []
    for r in lista:
        antes, despues = riesgos.inherente(r), riesgos.residual(r)
        if r["estado"] == "aceptada" and despues != antes:
            malos.append(f"{r['id']}: acepta pero cambia el riesgo")
        elif r["estado"] != "aceptada" and despues >= antes:
            malos.append(f"{r['id']}: mitiga y no baja el riesgo")
    return not malos, "; ".join(malos) or "toda mitigacion baja el riesgo"


def evidencia_ejecutada(lista):
    veredictos = {f"{'fuga' if i[0] == 'F' else 'alucinacion' if i[0] == 'H' else 'ataques'}:{i}": estado
                  for i, _, estado, _ in resultados()}
    malos = []
    for r in lista:
        for ref in r["evidencia"]:
            if ref.startswith("pruebas:"):
                hecho = subprocess.run([sys.executable, "-m", "pytest", "-q", ref.split(":", 1)[1]], capture_output=True)
                veredictos[ref] = "PASA" if hecho.returncode == 0 else "FALLA"
            esperado = "LIMITE" if r["estado"] == "aceptada" else "PASA"
            if veredictos.get(ref, "DESCONOCIDA") != esperado:
                malos.append(f"{r['id']}: {ref} -> {veredictos.get(ref, 'DESCONOCIDA')}")
    total = sum(len(r["evidencia"]) for r in lista)
    return not malos, "; ".join(malos) or f"{total} evidencias, todas como se declaro"


def limites_declarados(lista):
    en_codigo = {a["id"] for a in ATAQUES if "hallazgo" in a} | {s["id"] for s in SONDAS if "decision" in s}
    cubiertos = {x for r in lista for x in r.get("limites", [])}
    malos = [f"{r['id']}: sin nota o sin limites" for r in lista
             if r["estado"] != "verificada" and (len(r.get("nota", "")) < MIN_NOTA or not r.get("limites"))]
    if sin := sorted(en_codigo - cubiertos):
        malos.append(f"limitaciones sin riesgo: {sin}")
    return not malos, "; ".join(malos) or f"{len(en_codigo)} limitaciones del codigo, cada una cubierta"


def supervision(lista):
    malos = [f"{r['id']}: {riesgos.categoria(riesgos.residual(r))} sin supervision" for r in lista
             if riesgos.categoria(riesgos.residual(r)) in ("ALTO", "CRITICO") and not r.get("supervision")]
    return not malos, "; ".join(malos) or "los riesgos altos que quedan tienen supervision"


def registro_vigente():
    if not riesgos.REGISTRO.exists():
        return False, f"no existe {riesgos.REGISTRO}"
    m = re.search(r"Huella de la matriz: ([0-9a-f]{12})", riesgos.REGISTRO.read_text(encoding="utf-8"))
    if not m or m[1] != riesgos.huella():
        return False, f"registro viejo: la matriz es {riesgos.huella()}"
    return True, f"registro de la matriz {m[1]}"


def main():
    lista = riesgos.RIESGOS
    comprobaciones = [
        ("RIE-1", "estructura", estructura(lista)),
        ("RIE-2", "residual coherente", residual_coherente(lista)),
        ("RIE-3", "evidencia", evidencia_ejecutada(lista)),
        ("RIE-4", "limitaciones", limites_declarados(lista)),
        ("RIE-5", "supervision", supervision(lista)),
        ("RIE-6", "registro vigente", registro_vigente()),
    ]
    for id_, nombre, (ok, evidencia) in comprobaciones:
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}")
    cumplidas = sum(ok for _, _, (ok, _) in comprobaciones)
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return 0 if cumplidas == len(comprobaciones) else 1


if __name__ == "__main__":
    sys.exit(main())
