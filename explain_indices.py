"""Evidencia de explain(): ANTES (COLLSCAN forzado con hint $natural) vs DESPUÉS (índice).

Uso:
  python explain_indices.py            # sobre las colecciones reales
  python explain_indices.py --masivo   # crea 'demo_explain' con 50,000 libros sintéticos
                                       # para que la diferencia sea evidente
"""
import random
import sys

import mongo_db


def etapas(plan, acumulado=None):
    acumulado = [] if acumulado is None else acumulado
    if isinstance(plan, dict):
        if "stage" in plan:
            acumulado.append(plan["stage"] + (f"({plan['indexName']})" if "indexName" in plan else ""))
        for v in plan.values():
            etapas(v, acumulado)
    elif isinstance(plan, list):
        for v in plan:
            etapas(v, acumulado)
    return acumulado


def explicar(coleccion, filtro, hint=None):
    cmd = {"find": coleccion, "filter": filtro}
    if hint:
        cmd["hint"] = hint
    r = mongo_db.db().command({"explain": cmd, "verbosity": "executionStats"})
    es = r["executionStats"]
    return (" > ".join(reversed(etapas(r["queryPlanner"]["winningPlan"]))),
            es["totalDocsExamined"], es["nReturned"], es["executionTimeMillis"])


def reporte(titulo, coleccion, filtro, indice):
    print(f"\n=== {titulo} ===\nfiltro: {filtro}  (índice esperado: {indice})")
    for etiqueta, hint in (("ANTES  (sin índice)", {"$natural": 1}), ("DESPUÉS (con índice)", None)):
        plan, examinados, devueltos, ms = explicar(coleccion, filtro, hint)
        print(f"  {etiqueta}: {plan} | docs examinados={examinados} | devueltos={devueltos} | {ms} ms")


def poblar_demo(n=50000):
    col = mongo_db.db()["demo_explain"]
    col.drop()
    generos = ["ciencia ficcion", "fantasia", "novela", "misterio", "divulgacion", "terror"]
    col.insert_many([{"id": f"demo{i:06d}", "genero": random.choice(generos),
                      "anio": random.randint(1900, 2024), "disponible": random.random() < 0.8}
                     for i in range(n)])
    col.create_index("id", unique=True)
    col.create_index([("genero", 1), ("anio", 1)])
    col.create_index("disponible")
    return "demo_explain"


if __name__ == "__main__":
    mongo_db.inicializar()
    if "--masivo" in sys.argv:
        c = poblar_demo()
        reporte("Ficha por id (puente Chroma -> Mongo)", c, {"id": "demo025000"}, "id")
        reporte("Catálogo por género y año", c, {"genero": "fantasia", "anio": 1999}, "genero_1_anio_1")
        reporte("Libros disponibles de un género", c, {"disponible": False, "genero": "terror"}, "disponible")
    else:
        reporte("Ficha por id (puente Chroma -> Mongo)", "libros", {"id": "libro01"}, "idx_libros_id")
        reporte("Catálogo por género y año", "libros", {"genero": "ciencia ficcion", "anio": 2011}, "idx_libros_genero_anio")
        reporte("Libros disponibles", "libros", {"disponible": True}, "idx_libros_disponible")
        reporte("Préstamos activos de una persona", "prestamos",
                {"persona_id": "per-00000000", "estado": "activo"}, "idx_prestamos_persona_estado")
