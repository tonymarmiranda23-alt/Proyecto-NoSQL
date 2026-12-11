"""Lógica de libros: mantiene sincronizadas MongoDB y Chroma."""
import csv
import json
import traceback

from pymongo.errors import DuplicateKeyError, WriteError

import chroma_db
import mongo_db
from validaciones import validar_libro


def alta_libro(datos):
    doc, sinopsis = validar_libro(datos)
    try:
        mongo_db.libros().insert_one(doc)
    except DuplicateKeyError:
        raise ValueError(f"Ya existe un libro con id '{doc['id']}'")
    except WriteError as e:
        raise ValueError(f"MongoDB rechazó el documento: {e}")
    try:
        chroma_db.guardar(doc["id"], sinopsis)
    except Exception:
        mongo_db.libros().delete_one({"id": doc["id"]})  # compensación
        raise


def cargar_lote(ruta):
    """Carga CSV (UTF-8) o JSON (lista de objetos). Devuelve (ok, errores)."""
    if ruta.lower().endswith(".json"):
        with open(ruta, encoding="utf-8") as f:
            filas = json.load(f)
    else:
        with open(ruta, encoding="utf-8-sig", newline="") as f:
            filas = list(csv.DictReader(f))
    ok, errores = 0, []
    for i, fila in enumerate(filas, start=1):
        try:
            alta_libro(fila)
            ok += 1
        except Exception as e:
            traceback.print_exc()
            errores.append(f"Fila {i} ({fila.get('id', '?')}): {e}")
    return ok, errores


def obtener_libro(id_):
    """Ficha de Mongo + sinopsis (que vive solo en Chroma)."""
    ficha = mongo_db.libros().find_one({"id": id_}, {"_id": 0})
    if ficha:
        ficha["sinopsis"] = chroma_db.obtener_sinopsis(id_)
    return ficha


def buscar_semantico(consulta, n=10, solo_disponibles=False):
    """Chroma -> ids ordenados por parecido; Mongo -> fichas completas."""
    pares = chroma_db.buscar(consulta, n * 4 if solo_disponibles else n)
    ids = [i for i, _ in pares]
    fichas = {f["id"]: f for f in
              mongo_db.libros().find({"id": {"$in": ids}}, {"_id": 0})}
    res = []
    for id_, dist in pares:
        f = fichas.get(id_)
        if not f or (solo_disponibles and not f["disponible"]):
            continue
        f["similitud"] = round(1 - dist, 3)
        res.append(f)
    return res[:n]


def listar_libros(genero=None, anio=None, disponible=None):
    filtro = {}
    if genero:
        filtro["genero"] = genero
    if anio not in (None, ""):
        filtro["anio"] = int(anio)
    if disponible is not None:
        filtro["disponible"] = disponible
    return list(mongo_db.libros().find(filtro, {"_id": 0}).sort("titulo", 1))


def generos():
    return sorted(mongo_db.libros().distinct("genero"))


def actualizar_libro(id_, datos):
    """Devuelve True si se recalculó el vector (cambió la sinopsis)."""
    original = mongo_db.libros().find_one({"id": id_}, {"_id": 0})
    if not original:
        raise ValueError("El libro no existe")
    doc, sinopsis = validar_libro({**datos, "id": id_})
    doc["disponible"] = original["disponible"]  # la disponibilidad solo la mueven los préstamos
    sinopsis_vieja = chroma_db.obtener_sinopsis(id_)
    try:
        mongo_db.libros().replace_one({"id": id_}, doc)
    except WriteError as e:
        raise ValueError(f"MongoDB rechazó el documento: {e}")
    if sinopsis.strip() != sinopsis_vieja.strip():
        try:
            chroma_db.guardar(id_, sinopsis)
        except Exception:
            mongo_db.libros().replace_one({"id": id_}, original)
            raise
        return True
    return False


def borrar_libro(id_):
    ficha = mongo_db.libros().find_one({"id": id_}, {"_id": 0})
    if not ficha:
        raise ValueError("El libro no existe")
    if not ficha["disponible"]:
        raise ValueError("El libro está prestado; registra su devolución antes de borrarlo")
    mongo_db.libros().delete_one({"id": id_})
    try:
        chroma_db.borrar(id_)
    except Exception:
        mongo_db.libros().insert_one(ficha)  # compensación
        raise


def verificar_sincronia():
    """Compara ids de Mongo y Chroma. Devuelve (solo_mongo, solo_chroma)."""
    m = {d["id"] for d in mongo_db.libros().find({}, {"id": 1, "_id": 0})}
    c = chroma_db.todos_los_ids()
    return sorted(m - c), sorted(c - m)
